import React, { useState, useContext, useRef, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  ScrollView,
  ActivityIndicator,
  Platform,
  KeyboardAvoidingView,
  Share,
} from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Linking from 'expo-linking';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Colors } from '../../constants/Colors';
import { getUI } from '../../constants/Translations';
import { localizeApiError } from '../../constants/ApiErrors';
import { LanguageContext } from '../_layout';
import { Header } from '../../components/Header';
import { CitationChips } from '../../components/CitationChip';
import { CacheBadge } from '../../components/CacheBadge';
import { EmergencyBanner } from '../../components/EmergencyBanner';
import { speakLegalText, stopLegalSpeech, getSpeechLanguageCode } from '../../components/VoiceSpeech';
import {
  sendChatMessage,
  submitFeedback,
  fetchConversation,
  deleteConversation,
  CitationItem,
  EmergencyPayload,
} from '../../services/api';
import {
  detectLanguageFromText,
  pickRecognitionLanguage,
  SUPPORTED_LANGUAGE_CODES,
} from '../../services/languageDetect';

const CONVERSATION_STORAGE_KEY = 'nyayasathi:active_conversation';

interface Message {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  citations?: CitationItem[];
  isCached?: boolean;
  cacheType?: string;
  emergency?: EmergencyPayload;
  responseTimeMs?: number;
  feedback?: 'up' | 'down';
  /** The user question this answer belongs to, used by "Continue this topic". */
  question?: string;
  /** Context-aware next questions returned by the backend. */
  followUps?: string[];
}

function normalizeParam(value: string | string[] | undefined): string {
  if (Array.isArray(value)) return (value[0] || '').trim();
  return (value || '').trim();
}

export default function ChatScreen() {
  const { language, setLanguage } = useContext(LanguageContext);
  const t = getUI(language);
  
  const router = useRouter();
  const params = useLocalSearchParams<{ conversation?: string | string[] }>();
  const urlConversation = normalizeParam(params.conversation);

  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome-1',
      sender: 'assistant',
      text: t.chatWelcome,
      citations: [
        { act: 'Bharatiya Nagarik Suraksha Sanhita, 2023', section: 'Section 35', title: 'Arrest & Notice' },
        { act: 'Motor Vehicles Act, 1988', section: 'Section 208', title: 'Virtual Court' },
        { act: 'Consumer Protection Act, 2019', section: 'Section 35', title: 'e-Daakhil Filing' }
      ]
    }
  ]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isVoiceListening, setIsVoiceListening] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [contextQuery, setContextQuery] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [restoring, setRestoring] = useState(false);

  const scrollViewRef = useRef<ScrollView>(null);
  const inputRef = useRef<TextInput>(null);
  const restoredRef = useRef<string | null>(null);

  useEffect(() => {
    scrollViewRef.current?.scrollToEnd({ animated: true });
  }, [messages, loading]);

  // Keep the assistant welcome message in the language currently selected.
  useEffect(() => {
    setMessages((prev) =>
      prev.map((m) => (m.id === 'welcome-1' ? { ...m, text: t.chatWelcome } : m))
    );
  }, [language]);

  // Restore the latest conversation so a reload (or a shared link) continues
  // the same thread instead of starting from scratch.
  useEffect(() => {
    let active = true;
    (async () => {
      let stored = '';
      try {
        stored = (await AsyncStorage.getItem(CONVERSATION_STORAGE_KEY)) || '';
      } catch {
        stored = '';
      }
      const target = (urlConversation || stored).trim();
      if (!target || restoredRef.current === target) return;
      restoredRef.current = target;
      setRestoring(true);
      try {
        const conv = await fetchConversation(target);
        if (!active) return;
        setConversationId(conv.id);
        try {
          await AsyncStorage.setItem(CONVERSATION_STORAGE_KEY, conv.id);
        } catch {
          // Storage is a convenience; the in-memory thread still works.
        }
        if (conv.messages.length > 0) {
          let lastQuestion = '';
          const restored: Message[] = conv.messages.map((item) => {
            const isUser = item.role === 'user';
            if (isUser) lastQuestion = item.content;
            return {
              id: `hist-${item.id}`,
              sender: isUser ? 'user' : 'assistant',
              text: item.content,
              citations: item.citations,
              question: isUser ? undefined : lastQuestion,
            };
          });
          setMessages(restored);
          setBanner(t.conversationRestored);
        }
      } catch {
        if (!active) return;
        restoredRef.current = null;
        setConversationId(null);
        try {
          await AsyncStorage.removeItem(CONVERSATION_STORAGE_KEY);
        } catch {
          // Ignore storage errors.
        }
        setBanner(t.conversationRestoreFail);
      } finally {
        if (active) setRestoring(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [urlConversation]);

  useEffect(() => {
    if (!banner) return;
    const timer = setTimeout(() => setBanner(null), 6000);
    return () => clearTimeout(timer);
  }, [banner]);

  const handleSend = async (overrideText?: string, languageOverride?: string) => {
    const raw = typeof overrideText === 'string' ? overrideText : inputText;
    const q = raw.trim();
    if (!q || loading) return;

    const targetLanguage = languageOverride || language;

    setErrorMessage(null);
    const userMsgId = `user-${Date.now()}`;
    const userMessage: Message = {
      id: userMsgId,
      sender: 'user',
      text: q,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputText('');
    setLoading(true);

    try {
      const res = await sendChatMessage({
        message: q,
        language: targetLanguage,
        session_id: 'nyayasathi-session-1',
        conversation_id: conversationId || undefined,
        context_query: contextQuery || undefined,
      });

      if (res.conversation_id) {
        setConversationId(res.conversation_id);
        try {
          await AsyncStorage.setItem(CONVERSATION_STORAGE_KEY, res.conversation_id);
        } catch {
          // Storage is optional; conversation still continues in this session.
        }
      }

      const assistantMsg: Message = {
        id: `assist-${Date.now()}`,
        sender: 'assistant',
        text: res.answer,
        citations: res.citations,
        isCached: res.is_cached,
        cacheType: res.cache_type,
        emergency: res.emergency,
        responseTimeMs: res.response_time_ms,
        question: q,
        followUps: res.follow_up_suggestions || [],
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setContextQuery(null);
    } catch (err: any) {
      setErrorMessage(localizeApiError(err.message, language) || t.chatConnectFail);
    } finally {
      setLoading(false);
    }
  };

  const handleContinueTopic = (question?: string) => {
    if (!question) return;
    setContextQuery(question);
    setBanner(t.continueHint);
    setTimeout(() => inputRef.current?.focus(), 60);
  };

  const handleNewChat = async () => {
    const previous = conversationId;
    setMessages([
      {
        id: 'welcome-1',
        sender: 'assistant',
        text: t.chatWelcome,
        citations: [
          { act: 'Bharatiya Nagarik Suraksha Sanhita, 2023', section: 'Section 35', title: 'Arrest & Notice' },
          { act: 'Motor Vehicles Act, 1988', section: 'Section 208', title: 'Virtual Court' },
          { act: 'Consumer Protection Act, 2019', section: 'Section 35', title: 'e-Daakhil Filing' },
        ],
      },
    ]);
    setConversationId(null);
    setContextQuery(null);
    setBanner(null);
    setErrorMessage(null);
    restoredRef.current = null;
    try {
      await AsyncStorage.removeItem(CONVERSATION_STORAGE_KEY);
    } catch {
      // Ignore storage errors.
    }
    if (previous) {
      try {
        await deleteConversation(previous);
      } catch {
        // A missing conversation is already gone.
      }
    }
    router.replace('/chat');
  };

  const handleShareConversation = async () => {
    if (!conversationId) return;
    const link =
      Platform.OS === 'web' && typeof window !== 'undefined'
        ? `${window.location.origin}/chat?conversation=${encodeURIComponent(conversationId)}`
        : Linking.createURL('/chat', { queryParams: { conversation: conversationId } });
    try {
      if (Platform.OS === 'web' && typeof navigator !== 'undefined' && (navigator as any).clipboard) {
        await (navigator as any).clipboard.writeText(link);
        setBanner(t.linkCopied);
      } else {
        await Share.share({ message: link });
      }
    } catch {
      setBanner(t.linkCopyFail);
    }
  };

  const handleVoiceInput = () => {
    if (isVoiceListening) {
      setIsVoiceListening(false);
      return;
    }

    setErrorMessage(null);

    if (Platform.OS === 'web') {
      const SpeechRec =
        typeof window !== 'undefined' &&
        ((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);

      if (!SpeechRec) {
        setErrorMessage(t.chatMicUnavailable);
        return;
      }

      try {
        const rec = new SpeechRec();
        rec.lang = pickRecognitionLanguage(language);
        rec.interimResults = false;
        rec.maxAlternatives = 1;

        setIsVoiceListening(true);
        let captured = false;

        rec.onresult = (e: any) => {
          const speech = e.results?.[0]?.[0]?.transcript;
          if (speech && speech.trim()) {
            captured = true;
            setIsVoiceListening(false);
            // Follow the language actually spoken instead of the picked UI one.
            const detection = detectLanguageFromText(speech.trim(), language);
            const target =
              detection.confidence >= 0.55 &&
              SUPPORTED_LANGUAGE_CODES.includes(detection.language)
                ? detection.language
                : language;
            if (target !== language) setLanguage(target);
            handleSend(speech.trim(), target);
          }
        };
        rec.onerror = (e: any) => {
          setIsVoiceListening(false);
          if (!captured) {
            setErrorMessage(
              e?.error === 'not-allowed'
                ? t.chatMicDenied
                : t.chatSpeechNotRecognized
            );
          }
        };
        rec.onend = () => {
          setIsVoiceListening(false);
        };
        rec.start();
      } catch (e) {
        setIsVoiceListening(false);
        setErrorMessage(t.chatSpeechStartFail);
      }
      return;
    }

    setErrorMessage(t.chatVoiceMobileHint);
  };

  const handleSpeechToggle = (msgId: string, text: string) => {
    if (speakingMsgId === msgId) {
      stopLegalSpeech();
      setSpeakingMsgId(null);
    } else {
      setSpeakingMsgId(msgId);
      speakLegalText(text, language, () => {
        setSpeakingMsgId(null);
      });
    }
  };

  const handleFeedback = async (msgId: string, type: 'up' | 'down') => {
    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, feedback: type } : m))
    );
    try {
      await submitFeedback({
        rating: type === 'up' ? 5 : 2,
        category: 'chat_answer_accuracy',
        comment: `User marked answer as ${type === 'up' ? 'helpful' : 'flagged'}`,
        message_id: msgId,
        is_flagged: type === 'down',
      });
    } catch (e) {
      console.warn('Feedback submit error:', e);
    }
  };

  const lastAssistantId = [...messages].reverse().find((m) => m.sender === 'assistant')?.id;

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      style={styles.container}
    >
      <Header currentLanguage={language} onLanguageChange={setLanguage} />

      <View style={styles.toolbar}>
        <TouchableOpacity style={styles.toolbarButton} onPress={handleNewChat}>
          <Text style={styles.toolbarButtonText}>＋ {t.newChat}</Text>
        </TouchableOpacity>
        {conversationId && (
          <TouchableOpacity style={styles.toolbarButton} onPress={handleShareConversation}>
            <Text style={styles.toolbarButtonText}>🔗 {t.shareConversation}</Text>
          </TouchableOpacity>
        )}
      </View>

      {banner && (
        <TouchableOpacity style={styles.infoBanner} onPress={() => setBanner(null)}>
          <Text style={styles.infoBannerText}>ℹ️ {banner}</Text>
        </TouchableOpacity>
      )}

      <ScrollView
        ref={scrollViewRef}
        contentContainerStyle={styles.chatScroll}
        keyboardShouldPersistTaps="handled"
      >
        {messages.map((msg) => {
          const isUser = msg.sender === 'user';
          const isSpeaking = speakingMsgId === msg.id;

          return (
            <View
              key={msg.id}
              style={[
                styles.messageRow,
                isUser ? styles.userRow : styles.assistantRow,
              ]}
            >
              {!isUser && (
                <View style={styles.assistantAvatar}>
                  <Text style={styles.avatarIcon}>⚖️</Text>
                </View>
              )}

              <View
                style={[
                  styles.bubble,
                  isUser ? styles.userBubble : styles.assistantBubble,
                ]}
              >
                {/* Emergency banner on assistant messages if triggered */}
                {!isUser && msg.emergency && (
                  <EmergencyBanner emergency={msg.emergency} language={language} />
                )}

                {/* Cached badge */}
                {!isUser && msg.isCached && (
                  <CacheBadge cacheType={msg.cacheType} language={language} />
                )}

                <Text
                  style={[
                    styles.messageText,
                    isUser ? styles.userText : styles.assistantText,
                  ]}
                >
                  {msg.text}
                </Text>

                {/* Citations as chips */}
                {!isUser && msg.citations && msg.citations.length > 0 && (
                  <CitationChips citations={msg.citations} language={language} />
                )}

                {/* Context-aware next questions, only under the newest answer */}
                {!isUser &&
                  msg.id === lastAssistantId &&
                  msg.followUps &&
                  msg.followUps.length > 0 && (
                    <View style={styles.followUpBox}>
                      <Text style={styles.followUpHeading}>{t.followUpHeading}</Text>
                      <View style={styles.followUpChips}>
                        {msg.followUps.map((suggestion, index) => (
                          <TouchableOpacity
                            key={`${msg.id}-follow-${index}`}
                            style={styles.followUpChip}
                            onPress={() => handleSend(suggestion)}
                          >
                            <Text style={styles.followUpChipText}>{suggestion}</Text>
                          </TouchableOpacity>
                        ))}
                      </View>
                    </View>
                  )}

                {/* Assistant footer: Latency, TTS, Thumbs Up / Down */}
                {!isUser && (
                  <View style={styles.bubbleFooter}>
                    <View style={styles.leftActions}>
                      <TouchableOpacity
                        style={[styles.ttsButton, isSpeaking && styles.ttsActive]}
                        onPress={() => handleSpeechToggle(msg.id, msg.text)}
                      >
                        <Text style={styles.ttsIcon}>{isSpeaking ? '⏹️' : '🔊'}</Text>
                        <Text style={styles.ttsLabel}>
                          {isSpeaking ? t.stopSpeech : t.speakText}
                        </Text>
                      </TouchableOpacity>

                      {msg.question && (
                        <TouchableOpacity
                          style={[
                            styles.ttsButton,
                            contextQuery === msg.question && styles.continueActive,
                          ]}
                          onPress={() => handleContinueTopic(msg.question)}
                        >
                          <Text style={styles.ttsLabel}>↩ {t.continueTopic}</Text>
                        </TouchableOpacity>
                      )}

                      {msg.responseTimeMs !== undefined && (
                        <Text style={styles.latencyText}>
                          ⏱️ {msg.responseTimeMs} ms
                        </Text>
                      )}
                    </View>

                    <View style={styles.feedbackButtons}>
                      <TouchableOpacity
                        style={[
                          styles.feedbackBtn,
                          msg.feedback === 'up' && styles.feedbackSelected,
                        ]}
                        onPress={() => handleFeedback(msg.id, 'up')}
                      >
                        <Text style={styles.feedbackEmoji}>👍</Text>
                      </TouchableOpacity>
                      <TouchableOpacity
                        style={[
                          styles.feedbackBtn,
                          msg.feedback === 'down' && styles.feedbackSelectedDown,
                        ]}
                        onPress={() => handleFeedback(msg.id, 'down')}
                      >
                        <Text style={styles.feedbackEmoji}>👎</Text>
                      </TouchableOpacity>
                    </View>
                  </View>
                )}
              </View>
            </View>
          );
        })}

        {restoring && (
          <View style={[styles.messageRow, styles.assistantRow]}>
            <View style={styles.assistantAvatar}>
              <Text style={styles.avatarIcon}>⚖️</Text>
            </View>
            <View style={[styles.bubble, styles.assistantBubble, styles.loadingBubble]}>
              <ActivityIndicator color={Colors.gold} size="small" />
              <Text style={styles.loadingText}>{t.conversationRestored}</Text>
            </View>
          </View>
        )}

        {loading && (
          <View style={[styles.messageRow, styles.assistantRow]}>
            <View style={styles.assistantAvatar}>
              <Text style={styles.avatarIcon}>⚖️</Text>
            </View>
            <View style={[styles.bubble, styles.assistantBubble, styles.loadingBubble]}>
              <ActivityIndicator color={Colors.gold} size="small" />
              <Text style={styles.loadingText}>{t.chatRetrieving}</Text>
            </View>
          </View>
        )}

        {errorMessage && (
          <View style={styles.errorBanner}>
            <Text style={styles.errorText}>⚠️ {errorMessage}</Text>
          </View>
        )}
      </ScrollView>

      {/* Quick suggestions */}
      <View style={styles.quickSuggestionsContainer}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.quickSuggestionsContent}>
          <TouchableOpacity
            style={styles.suggestionChip}
            onPress={() => handleSend('What is Zero FIR and where can it be filed?')}
          >
            <Text style={styles.suggestionChipText}>{t.chipZeroFir}</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.suggestionChip}
            onPress={() => handleSend('Can police arrest a woman after sunset?')}
          >
            <Text style={styles.suggestionChipText}>{t.chipWomenArrest}</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.suggestionChip}
            onPress={() => handleSend('What is the penalty for driving without a helmet under Motor Vehicles Act?')}
          >
            <Text style={styles.suggestionChipText}>{t.chipHelmet}</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.suggestionChip}
            onPress={() => handleSend('Can a store refuse refund for a defective product under Consumer Protection Act?')}
          >
            <Text style={styles.suggestionChipText}>{t.chipRefund}</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.suggestionChip}
            onPress={() => handleSend('What is the time limit for PIO to reply to an RTI application?')}
          >
            <Text style={styles.suggestionChipText}>{t.chipRti}</Text>
          </TouchableOpacity>
        </ScrollView>
      </View>

      {/* Active "Continue this topic" context */}
      {contextQuery && (
        <View style={styles.contextBanner}>
          <Text style={styles.contextText} numberOfLines={3}>
            ↩ {t.continuingTopic}: “{contextQuery}”
          </Text>
          <TouchableOpacity
            style={styles.contextStopButton}
            onPress={() => {
              setContextQuery(null);
              setBanner(null);
            }}
          >
            <Text style={styles.contextStopText}>{t.stopContinuing} ✕</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Input Bar */}
      <View style={styles.inputContainer}>
        <TouchableOpacity
          style={[styles.voiceMicBtn, isVoiceListening && styles.voiceMicBtnActive]}
          onPress={handleVoiceInput}
          activeOpacity={0.8}
        >
          <Text style={styles.voiceMicIcon}>{isVoiceListening ? '⏹️' : '🎙️'}</Text>
        </TouchableOpacity>

        <TextInput
          ref={inputRef}
          style={styles.textInput}
          placeholder={isVoiceListening ? t.chatListeningPlaceholder : t.typePlaceholder}
          placeholderTextColor="#A9A79F"
          value={inputText}
          onChangeText={setInputText}
          multiline={Platform.OS !== 'web'}
          maxLength={1000}
          onSubmitEditing={() => handleSend()}
          onKeyPress={(e: any) => {
            if (Platform.OS === 'web' && e.nativeEvent?.key === 'Enter' && !e.nativeEvent?.shiftKey) {
              e.preventDefault?.();
              handleSend();
            }
          }}
        />
        <TouchableOpacity
          style={[styles.sendButton, (!inputText.trim() || loading) && styles.sendDisabled]}
          onPress={() => handleSend()}
          disabled={!inputText.trim() || loading}
        >
          <Text style={styles.sendButtonText}>{t.send}</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  chatScroll: {
    padding: 14,
    paddingBottom: 20,
    maxWidth: 900,
    width: '100%',
    alignSelf: 'center',
  },
  messageRow: {
    flexDirection: 'row',
    marginVertical: 6,
    alignItems: 'flex-start',
  },
  userRow: {
    justifyContent: 'flex-end',
  },
  assistantRow: {
    justifyContent: 'flex-start',
  },
  assistantAvatar: {
    width: 34,
    height: 34,
    borderRadius: 0,
    backgroundColor: Colors.navy,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 8,
    marginTop: 2,
    borderWidth: 2,
    borderColor: Colors.gold,
  },
  avatarIcon: {
    fontSize: 16,
  },
  bubble: {
    maxWidth: Platform.OS === 'web' ? '82%' : '88%',
    borderRadius: 0,
    padding: 14,
  },
  userBubble: {
    backgroundColor: Colors.navy,
    borderBottomRightRadius: 4,
  },
  assistantBubble: {
    backgroundColor: '#FFFDF7',
    borderColor: Colors.cardBorder,
    borderWidth: 2,
    borderBottomLeftRadius: 4,
    ...Platform.select({
      web: { boxShadow: '5px 5px 0 #111111' },
      default: { elevation: 4 },
    }),
  },
  messageText: {
    fontSize: 14.5,
    lineHeight: 22,
  },
  userText: {
    color: '#FFFDF7',
    fontWeight: '500',
  },
  assistantText: {
    color: Colors.textPrimary,
  },
  bubbleFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 10,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: '#ECE7DC',
  },
  leftActions: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  ttsButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFDF7',
    borderColor: '#111111',
    borderWidth: 2,
    borderRadius: 0,
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  ttsActive: {
    backgroundColor: Colors.cacheBadgeBg,
    borderColor: Colors.gold,
  },
  ttsIcon: {
    fontSize: 12,
    marginRight: 4,
  },
  ttsLabel: {
    fontSize: 11,
    fontWeight: '700',
    color: Colors.navy,
  },
  latencyText: {
    fontSize: 11,
    color: Colors.textMuted,
  },
  feedbackButtons: {
    flexDirection: 'row',
    gap: 4,
  },
  feedbackBtn: {
    padding: 4,
    borderRadius: 0,
    backgroundColor: '#FFFDF7',
    borderColor: '#111111',
    borderWidth: 2,
  },
  feedbackSelected: {
    backgroundColor: '#E6F6EC',
    borderColor: '#00A86B',
  },
  feedbackSelectedDown: {
    backgroundColor: '#FFE9E3',
    borderColor: '#FF3B00',
  },
  feedbackEmoji: {
    fontSize: 13,
  },
  loadingBubble: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingVertical: 12,
  },
  loadingText: {
    fontSize: 13,
    color: Colors.textSecondary,
    fontStyle: 'italic',
  },
  errorBanner: {
    backgroundColor: '#FFE9E3',
    borderColor: '#FF3B00',
    borderWidth: 2,
    borderRadius: 0,
    padding: 10,
    marginVertical: 8,
  },
  errorText: {
    color: '#C22A00',
    fontSize: 13,
  },
  inputContainer: {
    flexDirection: 'row',
    padding: 12,
    backgroundColor: '#FFFDF7',
    borderTopWidth: 1,
    borderTopColor: '#111111',
    maxWidth: 900,
    width: '100%',
    alignSelf: 'center',
    alignItems: 'flex-end',
    gap: 8,
  },
  textInput: {
    flex: 1,
    backgroundColor: '#FFFDF7',
    borderColor: '#111111',
    borderWidth: 2,
    borderRadius: 0,
    paddingHorizontal: 14,
    paddingVertical: 10,
    fontSize: 14,
    color: Colors.textPrimary,
    maxHeight: 120,
  },
  voiceMicBtn: {
    backgroundColor: '#ECE7DC',
    borderColor: '#111111',
    borderWidth: 3,
    borderRadius: 0,
    paddingHorizontal: 12,
    paddingVertical: 11,
    alignItems: 'center',
    justifyContent: 'center',
    ...Platform.select({
      web: { cursor: 'pointer' },
    }),
  },
  voiceMicBtnActive: {
    backgroundColor: '#FFE9E3',
    borderColor: '#FF3B00',
    borderWidth: 2,
  },
  voiceMicIcon: {
    fontSize: 18,
  },
  sendButton: {
    backgroundColor: Colors.navy,
    borderRadius: 0,
    paddingHorizontal: 18,
    paddingVertical: 12,
    borderWidth: 2,
    borderColor: Colors.gold,
    ...Platform.select({
      web: { cursor: 'pointer' },
    }),
  },
  sendDisabled: {
    backgroundColor: '#A9A79F',
    borderColor: '#A9A79F',
    opacity: 0.6,
  },
  sendButtonText: {
    color: '#FFFDF7',
    fontWeight: '800',
    fontSize: 14,
  },
  quickSuggestionsContainer: {
    backgroundColor: '#FFFDF7',
    borderTopWidth: 1,
    borderTopColor: '#111111',
    paddingVertical: 8,
  },
  quickSuggestionsContent: {
    paddingHorizontal: 14,
    gap: 8,
    alignItems: 'center',
  },
  suggestionChip: {
    backgroundColor: '#FFFDF7',
    borderColor: '#111111',
    borderWidth: 2,
    borderRadius: 0,
    paddingHorizontal: 12,
    paddingVertical: 6,
    ...Platform.select({
      web: { cursor: 'pointer' },
    }),
  },
  suggestionChipText: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.navy,
  },
  toolbar: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 8,
    backgroundColor: '#FFFDF7',
    borderBottomWidth: 1,
    borderBottomColor: '#111111',
    maxWidth: 900,
    width: '100%',
    alignSelf: 'center',
  },
  toolbarButton: {
    backgroundColor: '#FFFDF7',
    borderColor: '#111111',
    borderWidth: 2,
    borderRadius: 0,
    paddingHorizontal: 12,
    paddingVertical: 6,
    ...Platform.select({
      web: { cursor: 'pointer' },
    }),
  },
  toolbarButtonText: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.navy,
  },
  infoBanner: {
    backgroundColor: Colors.cacheBadgeBg,
    borderBottomWidth: 1,
    borderBottomColor: Colors.gold,
    paddingHorizontal: 14,
    paddingVertical: 8,
    maxWidth: 900,
    width: '100%',
    alignSelf: 'center',
  },
  infoBannerText: {
    fontSize: 12.5,
    fontWeight: '600',
    color: Colors.navy,
  },
  followUpBox: {
    marginTop: 12,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: '#ECE7DC',
  },
  followUpHeading: {
    fontSize: 11.5,
    fontWeight: '800',
    color: Colors.textMuted,
    textTransform: 'uppercase',
    letterSpacing: 0.4,
    marginBottom: 6,
  },
  followUpChips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
  },
  followUpChip: {
    backgroundColor: '#FFFDF7',
    borderColor: Colors.navy,
    borderWidth: 1.5,
    borderRadius: 0,
    paddingHorizontal: 10,
    paddingVertical: 6,
    ...Platform.select({
      web: { cursor: 'pointer' },
    }),
  },
  followUpChipText: {
    fontSize: 12.5,
    fontWeight: '600',
    color: Colors.navy,
  },
  continueActive: {
    backgroundColor: Colors.cacheBadgeBg,
    borderColor: Colors.gold,
  },
  contextBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    backgroundColor: Colors.cacheBadgeBg,
    borderTopWidth: 2,
    borderTopColor: Colors.gold,
    paddingHorizontal: 14,
    paddingVertical: 8,
    maxWidth: 900,
    width: '100%',
    alignSelf: 'center',
  },
  contextText: {
    flex: 1,
    fontSize: 12.5,
    fontWeight: '600',
    color: Colors.navy,
  },
  contextStopButton: {
    borderColor: '#111111',
    borderWidth: 1.5,
    borderRadius: 0,
    paddingHorizontal: 8,
    paddingVertical: 4,
    backgroundColor: '#FFFDF7',
    ...Platform.select({
      web: { cursor: 'pointer' },
    }),
  },
  contextStopText: {
    fontSize: 11,
    fontWeight: '700',
    color: '#C22A00',
  },
});
