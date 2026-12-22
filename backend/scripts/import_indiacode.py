"""Import authoritative central Act text from India Code into data/laws.

India Code (https://indiacode.gov.in) is the Government of India's official
repository. Each section is a DSpace record linked to its Act by
``dc.identifier.act_id``; the section body is in
``dc.identifier.section_page_note``.

The importer writes one text file per Act in the format the local RAG ingester
already understands::

    [ACT: The Motor Vehicles Act, 1988]
    [CATEGORY: traffic]

    [SECTION: 129]
    Title: Duty to wear protective headgear.
    <section text>

Usage::

    python -m backend.scripts.import_indiacode            # all Acts
    python -m backend.scripts.import_indiacode --act bns  # one Act
    python -m backend.scripts.import_indiacode --force    # refetch

The site asks callers to make one request at a time; the importer pauses
between requests and retries with backoff.
"""

from __future__ import annotations

import argparse
import html
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from backend.config import DATA_LAWS_DIR

BASE = "https://indiacode.gov.in/server/api"
PAUSE_SECONDS = 1.2
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)

logger = logging.getLogger("indiacode")

# Curated citizen-facing central Acts. Old labour statutes (Payment of Wages,
# Minimum Wages, Factories, Industrial Disputes, PF, ESI, Gratuity, Maternity
# Benefit, Bonus) are not listed separately: the four labour codes below
# consolidate them and are the law in force.
ACTS: List[Dict[str, str]] = [
    # Criminal law
    {"key": "bns", "title": "The Bharatiya Nyaya Sanhita, 2023", "act_id": "AC_CEN_5_23_00048_2023-45_1719292564123", "category": "criminal", "file": "bharatiya_nyaya_sanhita.txt"},
    {"key": "bnss", "title": "The Bharatiya Nagarik Suraksha Sanhita, 2023", "act_id": "AC_CEN_5_23_00049_202346_1719552320687", "category": "criminal", "file": "bharatiya_nagarik_suraksha_sanhita.txt"},
    {"key": "bsa", "title": "The Bharatiya Sakshya Adhiniyam, 2023", "act_id": "AC_CEN_5_23_00049_2023-47_1719292804654", "category": "criminal", "file": "bharatiya_sakshya_adhiniyam.txt"},
    {"key": "scst", "title": "The Scheduled Castes and the Scheduled Tribes (Prevention of Atrocities) Act, 1989", "act_id": "AC_CEN_25_35_00002_198933_1517807322896", "category": "criminal", "file": "sc_st_atrocities_act.txt"},
    # Traffic
    {"key": "mva", "title": "The Motor Vehicles Act, 1988", "act_id": "AC_CEN_30_42_00009_198859_1517807326286", "category": "traffic", "file": "motor_vehicles_act.txt"},
    # Consumer, RTI, legal aid
    {"key": "cpa", "title": "The Consumer Protection Act, 2019", "act_id": "AC_CEN_21_44_00007_201935_1596441164903", "category": "consumer", "file": "consumer_protection_act.txt"},
    {"key": "sog", "title": "The Sale of Goods Act, 1930", "act_id": "AC_CEN_3_20_00059_193003_1523350185738", "category": "consumer", "file": "sale_of_goods_act.txt"},
    {"key": "rti", "title": "The Right to Information Act, 2005", "act_id": "AC_CEN_26_36_00004_200522_1517807322955", "category": "rti", "file": "rti_act_2005.txt"},
    {"key": "lsa", "title": "The Legal Services Authorities Act, 1987", "act_id": "AC_CEN_3_46_00003_198739_1517807322718", "category": "legal_aid", "file": "legal_services_authorities_act.txt"},
    # Family and personal law
    {"key": "hma", "title": "The Hindu Marriage Act, 1955", "act_id": "AC_CEN_3_20_00004_195525_1517807318992", "category": "family", "file": "hindu_marriage_act.txt"},
    {"key": "sma", "title": "The Special Marriage Act, 1954", "act_id": "AC_CEN_3_20_00019_195443_1517807321908", "category": "family", "file": "special_marriage_act.txt"},
    {"key": "hama", "title": "The Hindu Adoptions and Maintenance Act, 1956", "act_id": "AC_CEN_3_20_00015_195678_1517807320925", "category": "family", "file": "hindu_adoptions_maintenance_act.txt"},
    {"key": "hsa", "title": "The Hindu Succession Act, 1956", "act_id": "AC_CEN_3_20_00027_195630_1517807324239", "category": "family", "file": "hindu_succession_act.txt"},
    {"key": "isa", "title": "The Indian Succession Act, 1925", "act_id": "AC_CEN_3_20_00058_192539_1523349789879", "category": "family", "file": "indian_succession_act.txt"},
    {"key": "pwdva", "title": "The Protection of Women from Domestic Violence Act, 2005", "act_id": "AC_CEN_13_14_00008_200543_1517807325788", "category": "family", "file": "domestic_violence_act.txt"},
    {"key": "dowry", "title": "The Dowry Prohibition Act, 1961", "act_id": "AC_CEN_13_14_00003_196128_1517807322681", "category": "family", "file": "dowry_prohibition_act.txt"},
    {"key": "pcma", "title": "The Prohibition of Child Marriage Act, 2006", "act_id": "AC_CEN_13_14_00001_200706_1517807317592", "category": "family", "file": "child_marriage_act.txt"},
    {"key": "posh", "title": "The Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013", "act_id": "AC_CEN_13_14_00009_201314_1517807327213", "category": "family", "file": "workplace_harassment_act.txt"},
    {"key": "gwa", "title": "The Guardians and Wards Act, 1890", "act_id": "AC_CEN_3_20_00047_189008_1523274313365", "category": "family", "file": "guardians_and_wards_act.txt"},
    {"key": "mwm", "title": "The Muslim Women (Protection of Rights on Marriage) Act, 2019", "act_id": "AC_CEN_3_20_00069_201920_1565334896444", "category": "family", "file": "muslim_women_marriage_act.txt"},
    {"key": "icm", "title": "The Indian Christian Marriage Act, 1872", "act_id": "AC_CEN_3_20_00036_187215_1523269135126", "category": "family", "file": "indian_christian_marriage_act.txt"},
    {"key": "mwp", "title": "The Maintenance and Welfare of Parents and Senior Citizens Act, 2007", "act_id": "AC_CEN_25_35_00007_200756_1517807326382", "category": "senior", "file": "senior_citizens_act.txt"},
    # Labour codes
    {"key": "wages", "title": "The Code on Wages, 2019", "act_id": "AC_CEN_6_0_00035_201929_1608714855550", "category": "labour", "file": "code_on_wages.txt"},
    {"key": "ir", "title": "The Industrial Relations Code, 2020", "act_id": "AC_CEN_6_0_00038_2020-35_1764741523513", "category": "labour", "file": "industrial_relations_code.txt"},
    {"key": "ss", "title": "The Code on Social Security, 2020", "act_id": "AC_CEN_6_0_00036_202036_1623221080799", "category": "labour", "file": "social_security_code.txt"},
    {"key": "osh", "title": "The Occupational Safety, Health and Working Conditions Code, 2020", "act_id": "AC_CEN_6_0_00037_2020-37_1764583355013", "category": "labour", "file": "occupational_safety_code.txt"},
    # Property, rent and contracts
    {"key": "tpa", "title": "The Transfer of Property Act, 1882", "act_id": "AC_CEN_3_20_00042_188204_1523272233671", "category": "property", "file": "transfer_of_property_act.txt"},
    {"key": "registration", "title": "The Registration Act, 1908", "act_id": "AC_CEN_18_43_00004_190816_1523340837338", "category": "property", "file": "registration_act.txt"},
    {"key": "specific", "title": "The Specific Relief Act, 1963", "act_id": "AC_CEN_3_20_00009_196347_1517807320084", "category": "property", "file": "specific_relief_act.txt"},
    {"key": "easements", "title": "The Indian Easements Act, 1882", "act_id": "AC_CEN_3_20_00043_188205_1523272326474", "category": "property", "file": "easements_act.txt"},
    {"key": "contract", "title": "The Indian Contract Act, 1872", "act_id": "AC_CEN_3_20_00035_187209_1523268996428", "category": "business", "file": "indian_contract_act.txt"},
    {"key": "ni", "title": "The Negotiable Instruments Act, 1881", "act_id": "AC_CEN_2_33_00042_00042_1523271998701", "category": "business", "file": "negotiable_instruments_act.txt"},
    # Business and dispute resolution
    {"key": "partnership", "title": "The Indian Partnership Act, 1932", "act_id": "AC_CEN_22_0_00012_193209_1523350631460", "category": "business", "file": "indian_partnership_act.txt"},
    {"key": "llp", "title": "The Limited Liability Partnership Act, 2008", "act_id": "AC_CEN_22_29_00007_200906_1517807325904", "category": "business", "file": "llp_act.txt"},
    {"key": "companies", "title": "The Companies Act, 2013", "act_id": "AC_CEN_22_29_00008_201318_1517807327856", "category": "business", "file": "companies_act.txt"},
    {"key": "arbitration", "title": "The Arbitration and Conciliation Act, 1996", "act_id": "AC_CEN_3_46_00004_199626_1517807323919", "category": "business", "file": "arbitration_act.txt"},
    # Cyber and data
    {"key": "it", "title": "The Information Technology Act, 2000", "act_id": "AC_CEN_45_76_00001_200021_1517807324077", "category": "cyber", "file": "information_technology_act.txt"},
    {"key": "dpdp", "title": "The Digital Personal Data Protection Act, 2023", "act_id": "AC_CEN_45_0_00003_2023-22_1763464807080", "category": "cyber", "file": "data_protection_act.txt"},
    # Education, identity, utilities, welfare
    {"key": "rte", "title": "The Right of Children to Free and Compulsory Education Act, 2009", "act_id": "AC_CEN_9_9_00006_200935_1517807327595", "category": "education", "file": "rte_act.txt"},
    {"key": "passports", "title": "The Passports Act, 1967", "act_id": "AC_CEN_10_10_00008_196715_1517807321481", "category": "identity", "file": "passports_act.txt"},
    {"key": "aadhaar", "title": "The Aadhaar (Targeted Delivery of Financial and Other Subsidies, Benefits and Services) Act, 2016", "act_id": "AC_CEN_37_85_00001_201618_1517807328460", "category": "identity", "file": "aadhaar_act.txt"},
    {"key": "citizenship", "title": "The Citizenship Act, 1955", "act_id": "AC_CEN_5_40_00001_195557_1517807319455", "category": "identity", "file": "citizenship_act.txt"},
    {"key": "electricity", "title": "The Electricity Act, 2003", "act_id": "AC_CEN_19_22_00001_200336_1517807317930", "category": "utility", "file": "electricity_act.txt"},
    {"key": "pocso", "title": "The Protection of Children from Sexual Offences Act, 2012", "act_id": "AC_CEN_13_14_00005_201232_1517807323686", "category": "child", "file": "pocso_act.txt"},
    {"key": "jj", "title": "The Juvenile Justice (Care and Protection of Children) Act, 2015", "act_id": "AC_CEN_13_14_000010_201602_1517807328168", "category": "juvenile", "file": "juvenile_justice_act.txt"},
    {"key": "street", "title": "The Street Vendors (Protection of Livelihood and Regulation of Street Vending) Act, 2014", "act_id": "AC_CEN_47_83_00001_201407_1517807327761", "category": "livelihood", "file": "street_vendors_act.txt"},
    {"key": "nfsa", "title": "The National Food Security Act, 2013", "act_id": "AC_CEN_21_28_000010_201320_1517807327638", "category": "food", "file": "food_security_act.txt"},
]

# Superseded hand-written summaries. The official text above is authoritative;
# keeping both would duplicate sections in retrieval.
LEGACY_FILES = (
    "criminal_procedure_and_rights.txt",
    "penal_code_bns_mapping.txt",
    "evidence_act_bsa_mapping.txt",
)

# India Code's section API currently returns the body of BNSS s.59 under
# s.58 (whose title is the 24-hour detention rule). The official Gazette text
# is restored here so re-imports do not silently reintroduce the error.
SECTION_BODY_OVERRIDES: Dict[tuple, str] = {
    ("bnss", "58"): (
        "No police officer shall detain in custody a person arrested without warrant "
        "for a longer period than under all the circumstances of the case is reasonable, "
        "and such period shall not, in the absence of a special order of a Magistrate "
        "under section 187, exceed twenty-four hours exclusive of the time necessary "
        "for the journey from the place of arrest to the Magistrate's Court."
    ),
}

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})


def _get(params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for attempt in range(4):
        try:
            response = _SESSION.get(f"{BASE}/discover/search/objects", params=params, timeout=90)
            response.raise_for_status()
            time.sleep(PAUSE_SECONDS)
            return response.json()
        except Exception as exc:  # noqa: BLE001
            logger.warning("request failed (%s/%s): %s", attempt + 1, 4, exc)
            time.sleep(3 * (attempt + 1))
    return None


def _metadata(item: Dict[str, Any], key: str, default: str = "") -> str:
    values = (item.get("metadata") or {}).get(key) or []
    return str(values[0].get("value", default)) if values else default


def _clean_html(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    text = html.unescape(text)
    text = text.replace("\u00ad", "")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _order_key(order: str, fallback: int) -> float:
    match = re.match(r"\s*(\d+)", order or "")
    if match:
        return float(match.group(1))
    return float(10_000 + fallback)


def fetch_sections(act: Dict[str, str]) -> List[Dict[str, Any]]:
    """Fetch every SECTION record for one Act, sorted by statutory order."""
    act_id = act["act_id"]
    first = _get({"query": f'dc.identifier.act_id:"{act_id}"', "size": 100, "page": 0})
    if not first:
        return []
    result = first.get("_embedded", {}).get("searchResult", {})
    total_pages = int(result.get("page", {}).get("totalPages") or 1)
    total_elements = int(result.get("page", {}).get("totalElements") or 0)

    records: List[Dict[str, Any]] = []

    def collect(payload: Dict[str, Any]) -> None:
        for obj in payload.get("_embedded", {}).get("searchResult", {}).get("_embedded", {}).get("objects", []):
            item = obj["_embedded"]["indexableObject"]
            if _metadata(item, "dc.identifier.collection") != "SECTION":
                continue
            title = _clean_html(_metadata(item, "dc.title"))
            body = _clean_html(_metadata(item, "dc.identifier.section_page_note"))
            section = _metadata(item, "dc.identifier.section_number").strip()
            order = _metadata(item, "dc.identifier.order_number").strip()
            if not section and not title:
                continue
            if "[Omitted]" in title and len(body) < 120:
                continue
            records.append({"section": section, "order": order, "title": title, "body": body})

    collect(first)
    for page in range(1, total_pages):
        payload = _get({"query": f'dc.identifier.act_id:"{act_id}"', "size": 100, "page": page})
        if not payload:
            break
        collect(payload)

    # Keep the longest copy when India Code repeats an order number (amendment
    # records can point at the same section).
    unique: Dict[str, Dict[str, Any]] = {}
    for record in records:
        key = f"{record['order']}|{record['section']}"
        current = unique.get(key)
        if current is None or len(record["body"]) > len(current["body"]):
            unique[key] = record

    rows = list(unique.values())
    # Python empties a list while sorting it, so the fallback index has to be
    # captured before the sort rather than looked up inside the key function.
    rows = [row for _, row in sorted(
        enumerate(rows), key=lambda pair: _order_key(pair[1]["order"], pair[0])
    )]
    for row in rows:
        override = SECTION_BODY_OVERRIDES.get((act["key"], row["section"].strip()))
        if override:
            logger.info("%s: applied body override for section %s", act["key"], row["section"])
            row["body"] = override
    logger.info("%s: %s records (%s section rows)", act["key"], total_elements, len(rows))
    return rows


def render_act(act: Dict[str, str], rows: List[Dict[str, Any]]) -> str:
    parts = [f"[ACT: {act['title']}]", f"[CATEGORY: {act['category']}]", ""]
    for row in rows:
        section = row["section"] or "General"
        title = re.sub(r"^Section\s+[\w.-]+\.?\s*[—:-]?\s*", "", row["title"], flags=re.IGNORECASE).strip()
        body = row["body"].strip()
        parts.append(f"[SECTION: {section}]")
        if title:
            parts.append(f"Title: {title}")
        if body:
            parts.append(body)
        parts.append("")
    return "\n".join(parts).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--act", action="append", default=[], help="key to import (repeatable)")
    parser.add_argument("--force", action="store_true", help="refetch even if the file exists")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    DATA_LAWS_DIR.mkdir(parents=True, exist_ok=True)

    for legacy in LEGACY_FILES:
        path = DATA_LAWS_DIR / legacy
        if path.exists():
            path.unlink()
            logger.info("removed superseded summary %s", legacy)

    selected = [a for a in ACTS if not args.act or a["key"] in set(args.act)]
    if not selected:
        logger.error("No matching Acts for %s", args.act)
        return 1

    manifest_path = DATA_LAWS_DIR / "_manifest.json"
    manifest: Dict[str, Any] = {"source": BASE, "acts": []}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    done = {entry.get("key") for entry in manifest.get("acts", []) if entry.get("sections", 0) > 0}

    for act in selected:
        target = DATA_LAWS_DIR / act["file"]
        if target.exists() and act["key"] in done and not args.force:
            logger.info("skip %s (already imported)", act["key"])
            continue

        try:
            rows = fetch_sections(act)
        except Exception as exc:  # noqa: BLE001
            logger.error("skip %s: fetch failed: %s", act["key"], exc)
            continue
        if len(rows) < 3:
            logger.warning("skip %s: only %s section records (Act may need PDF extraction)", act["key"], len(rows))
            continue

        target.write_text(render_act(act, rows), encoding="utf-8")
        entry = {
            "key": act["key"],
            "title": act["title"],
            "act_id": act["act_id"],
            "category": act["category"],
            "file": act["file"],
            "sections": len(rows),
        }
        manifest["acts"] = [e for e in manifest.get("acts", []) if e.get("key") != act["key"]]
        manifest["acts"].append(entry)
        manifest["generated_at"] = datetime.now(timezone.utc).isoformat()
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        logger.info("wrote %s (%s sections, %.1f KB)", act["file"], len(rows), target.stat().st_size / 1024)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
