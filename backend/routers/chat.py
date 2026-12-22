import time
import logging
from typing import List

from fastapi import APIRouter, HTTPException

from backend.models.schemas import (
    ChatRequest,
    ChatResponse,
    Citation,
    ConversationResponse,
    ConversationMessage,
)
from backend.services.emergency_service import check_emergency
from backend.services.cache_service import cache_service
from backend.services.rag_service import rag_service
from backend.services import conversation_service
from backend.services.localization import detect_category
from backend.models.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Chat"])


def _citation_models(raw: List[dict]) -> List[Citation]:
    return [
        Citation(
            act=item.get("act", ""),
            section=item.get("section", ""),
            title=item.get("title", ""),
            summary=item.get("summary", ""),
        )
        for item in raw
        if isinstance(item, dict)
    ]


def _public_conversation(detail: dict) -> ConversationResponse:
    messages = []
    for item in detail.get("messages", []):
        messages.append(ConversationMessage(
            id=item["id"],
            role=item["role"],
            content=item["content"],
            citations=_citation_models(item.get("citations") or []),
            language=item.get("language"),
            category=item.get("category"),
            created_at=str(item.get("created_at") or ""),
        ))
    return ConversationResponse(
        id=detail["id"],
        language=detail.get("language") or "en",
        title=detail.get("title"),
        messages=messages,
        created_at=str(detail.get("created_at") or ""),
        updated_at=str(detail.get("updated_at") or ""),
    )


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    start_time = time.perf_counter()
    user_query = request.message.strip()
    if not user_query:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    lang = (request.language or "en").lower()

    # 1. Resolve the conversation and the earlier topic before touching the
    #    model, so short follow-ups ("what if they refuse?") retrieve the right
    #    statute instead of drifting to an unrelated Act.
    conversation = conversation_service.ensure_conversation(
        request.conversation_id, lang
    )
    conversation_id = conversation["id"]
    history = conversation_service.get_history(conversation_id)
    turn = conversation_service.resolve_turn(
        user_query, history, request.context_query
    )

    conversation_service.add_message(
        conversation_id=conversation_id,
        role="user",
        content=user_query,
        language=lang,
        category=detect_category(turn["resolved_query"]),
        title=conversation_service.conversation_title_from_query(user_query),
    )

    # 2. Emergency safety check applies to the new message, not to history.
    emergency_info = check_emergency(user_query)

    # 3. Cache lookup (exact + semantic) for fresh, non-follow-up questions.
    #    Follow-ups are context-specific and must never reuse another topic's
    #    cached answer.
    use_cache = (
        not request.force_refresh
        and not turn["is_follow_up"]
        and not request.context_query
    )
    if use_cache:
        cached_result = cache_service.get_cached_answer(
            user_query, lang, is_document_query=False
        )
        if cached_result:
            cached_answer, cached_citations_raw, cache_type = cached_result
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            citations = _citation_models(cached_citations_raw)
            category = detect_category(turn["resolved_query"])
            suggestions = conversation_service.build_follow_up_suggestions(
                category, lang, has_sources=bool(citations)
            )

            conversation_service.add_message(
                conversation_id=conversation_id,
                role="assistant",
                content=cached_answer,
                citations=[citation.model_dump() for citation in citations],
                language=lang,
                category=category,
            )

            try:
                with get_db() as conn:
                    conn.execute(
                        "INSERT INTO chat_logs "
                        "(session_id, conversation_id, question, answer, language, cached, response_time_ms) "
                        "VALUES (?, ?, ?, ?, ?, 1, ?)",
                        (
                            request.session_id,
                            conversation_id,
                            user_query,
                            cached_answer,
                            lang,
                            elapsed_ms,
                        ),
                    )
            except Exception as exc:  # noqa: BLE001 - telemetry must not break chat
                logger.warning("Error logging cached chat: %s", exc)

            return ChatResponse(
                answer=cached_answer,
                language=lang,
                citations=citations,
                is_cached=True,
                cache_type=cache_type,
                emergency=emergency_info,
                response_time_ms=round(elapsed_ms, 2),
                conversation_id=conversation_id,
                is_follow_up=turn["is_follow_up"],
                resolved_query=turn["resolved_query"],
                follow_up_suggestions=suggestions,
            )

    # 4. RAG retrieval & grounded generation.
    answer, citations = rag_service.answer_query(
        user_query,
        requested_language=lang,
        context_query=request.context_query,
        anchor_query=turn["anchor"],
        history=turn["history"],
        follow_up=turn["is_follow_up"],
    )
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    category = detect_category(turn["resolved_query"])
    suggestions = conversation_service.build_follow_up_suggestions(
        category, lang, has_sources=bool(citations), is_follow_up=turn["is_follow_up"]
    )

    # 5. Cache only fresh, self-contained questions. A follow-up answer is tied
    #    to one conversation and must not be served to a different citizen.
    if not turn["is_follow_up"] and not request.context_query:
        cache_service.store_cached_answer(
            question=user_query,
            language=lang,
            answer=answer,
            citations=[citation.model_dump() for citation in citations],
            is_general_knowledge=True,
            is_document_query=False,
        )

    conversation_service.add_message(
        conversation_id=conversation_id,
        role="assistant",
        content=answer,
        citations=[citation.model_dump() for citation in citations],
        language=lang,
        category=category,
    )

    # 6. Log chat telemetry.
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO chat_logs "
                "(session_id, conversation_id, question, answer, language, cached, response_time_ms) "
                "VALUES (?, ?, ?, ?, ?, 0, ?)",
                (
                    request.session_id,
                    conversation_id,
                    user_query,
                    answer,
                    lang,
                    elapsed_ms,
                ),
            )
    except Exception as exc:  # noqa: BLE001 - telemetry must not break chat
        logger.warning("Error logging chat: %s", exc)

    return ChatResponse(
        answer=answer,
        language=lang,
        citations=citations,
        is_cached=False,
        cache_type=None,
        emergency=emergency_info,
        response_time_ms=round(elapsed_ms, 2),
        conversation_id=conversation_id,
        is_follow_up=turn["is_follow_up"],
        resolved_query=turn["resolved_query"],
        follow_up_suggestions=suggestions,
    )


@router.get("/chat/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: str):
    """Restore a conversation so the citizen can continue on any device."""
    detail = conversation_service.get_conversation_detail(conversation_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return _public_conversation(detail)


@router.delete("/chat/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    """Remove a saved conversation and its messages."""
    deleted = conversation_service.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"status": "deleted", "conversation_id": conversation_id}
