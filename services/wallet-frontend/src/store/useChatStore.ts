import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import { createZustandStorage } from "../utils/storage";
import { chatService } from "../services/chat";
import { useAuthStore } from "./useAuthStore";
import { queryClient } from "../config/queryClient";
import {
	ChatCardViewSchema,
	type ChatCardValue,
	type ChatCardView,
} from "../schemas/chatCard.schema";
import type { ChatStreamCallbacks } from "../services/chat/IChatService";

export type ChatTextMessage = {
	id: string;
	role: "user" | "assistant";
	content: string;
};

/**
 * A card the assistant showed inline; `answer` holds the values once the user submitted it.
 * `closed` marks a card the server no longer takes an answer for, e.g. after the user typed instead
 * or the server rejected the answer.
 */
export type ChatCardMessage = {
	id: string;
	role: "card";
	toolCallId: string;
	interruptId: string;
	args: Record<string, unknown>;
	card: ChatCardView;
	answer?: Record<string, ChatCardValue>;
	closed?: boolean;
};

export type ChatMessage = ChatTextMessage | ChatCardMessage;

export const CHAT_GREETING_QUERY_KEY = ["chat-greeting"];

type ReplyOutcome = {
	succeeded: boolean;
	/** Tool calls whose results came back without an error, such as a saved card answer. */
	saved: Set<string>;
	status?: number;
};

interface ChatState {
	messages: ChatMessage[];
	isLoading: boolean;
	error: string | null;
	sendMessage: (text: string) => Promise<void>;
	answerCard: (
		toolCallId: string,
		values: Record<string, ChatCardValue>,
	) => Promise<void>;
	/** Starts a voice call whose transcripts join the chat; resolves to the function that hangs up. */
	startVoiceCall: (
		onEnd: (failed: boolean) => void,
	) => Promise<() => Promise<void>>;
	newChat: () => Promise<void>;
	clearError: () => void;
	reset: () => void;
}

export const useChatStore = create<ChatState>()(
	persist(
		(set, get) => {
			/**
			 * Streams one assistant reply into a new message. Cards the assistant shows
			 * are appended after its text. Resolves to whether the reply arrived, and
			 * which tool calls returned before it ended.
			 */
			const streamReply = async (
				request: (callbacks: ChatStreamCallbacks) => Promise<void>,
				onStarted?: () => void,
			): Promise<ReplyOutcome> => {
				const assistantId = crypto.randomUUID();
				set((s) => ({
					messages: [
						...s.messages,
						{ id: assistantId, role: "assistant" as const, content: "" },
					],
					isLoading: true,
					error: null,
				}));

				const outcome: ReplyOutcome = { succeeded: false, saved: new Set() };
				const fail = (message: string, status?: number) => {
					outcome.status = status;
					set((s) => ({
						messages: s.messages.filter((m) => m.id !== assistantId),
						isLoading: false,
						error: message,
					}));
				};

				try {
					await request({
						onRunStarted: onStarted,
						onResponse: (response) => {
							set((s) => ({
								messages: s.messages.map((m) =>
									m.id === assistantId ? { ...m, content: response } : m,
								),
							}));
						},
						onCard: ({ interruptId, toolCallId, card, args }) => {
							const view = ChatCardViewSchema.safeParse(card);
							if (!view.success) {
								return;
							}
							set((s) => ({
								messages: [
									...s.messages,
									{
										id: crypto.randomUUID(),
										role: "card" as const,
										toolCallId,
										interruptId,
										args,
										card: view.data,
									},
								],
							}));
						},
						onToolResult: (toolCallId, failed) => {
							if (!failed) {
								outcome.saved.add(toolCallId);
								void queryClient.invalidateQueries({ queryKey: ["profile"] });
								return;
							}
							// the model asks again; the rejected answer stays unsaved
							set((s) => ({
								messages: s.messages.map((m) =>
									m.role === "card" && m.toolCallId === toolCallId
										? { ...m, answer: undefined, closed: true }
										: m,
								),
							}));
						},
						onDone: () => {
							outcome.succeeded = true;
							set((s) => ({
								isLoading: false,
								messages: s.messages.filter(
									(m) =>
										m.id !== assistantId ||
										m.role !== "assistant" ||
										m.content.length > 0,
								),
							}));
							void queryClient.invalidateQueries({ queryKey: ["profile"] });
						},
						onError: fail,
					});
				} catch (e) {
					fail(e instanceof Error ? e.message : "Unknown error");
				}
				return outcome;
			};

			// bumped by newChat so an old call can't write into the new chat
			let conversation = 0;
			let endCall: (() => Promise<void>) | null = null;

			// the server answers any open card with the next message or call instead
			const closeOpenCards = () =>
				set((s) => ({
					messages: s.messages.map((m) =>
						m.role === "card" && m.answer === undefined
							? { ...m, closed: true }
							: m,
					),
				}));

			return {
				messages: [],
				isLoading: false,
				error: null,

				sendMessage: async (text: string) => {
					const trimmed = text.trim();
					if (!trimmed || get().isLoading) {
						return;
					}

					// TODO: When chat history is stored in the database, sync outgoing messages here

					set((s) => ({
						messages: [
							...s.messages,
							{
								id: crypto.randomUUID(),
								role: "user" as const,
								content: trimmed,
							},
						],
					}));
					await streamReply(
						(callbacks) =>
							chatService.sendMessage({ content: trimmed, ...callbacks }),
						closeOpenCards,
					);
				},

				answerCard: async (
					toolCallId: string,
					values: Record<string, ChatCardValue>,
				) => {
					const card = get().messages.find(
						(m): m is ChatCardMessage =>
							m.role === "card" && m.toolCallId === toolCallId,
					);
					if (
						!card ||
						card.answer !== undefined ||
						card.closed ||
						get().isLoading
					) {
						return;
					}

					const setAnswer = (
						value: Record<string, ChatCardValue> | undefined,
					) =>
						set((s) => ({
							messages: s.messages.map((m) =>
								m.id === card.id ? { ...m, answer: value } : m,
							),
						}));

					setAnswer(values);
					const { succeeded, saved, status } = await streamReply((callbacks) =>
						chatService.answerCard({
							interruptId: card.interruptId,
							args: card.args,
							values,
							...callbacks,
						}),
					);
					// the answer is saved once the card's call returns; a run can fail before that
					if (succeeded || saved.has(card.toolCallId)) {
						return;
					}
					set((s) => ({
						messages: s.messages.map((m) =>
							m.id === card.id
								? // a 409 means the card no longer takes an answer;
									// anything else lets the user submit it again
									{ ...m, answer: undefined, closed: status === 409 }
								: m,
						),
					}));
				},

				startVoiceCall: async (onEnd) => {
					const call = crypto.randomUUID();
					const started = conversation;
					const current = () => started === conversation;
					let end: (() => Promise<void>) | null = null;
					let ending: Promise<void> | null = null;
					// a newer call's hang-up stays pending
					const settle = () => {
						if (endCall === end) {
							endCall = null;
						}
					};
					const stop = await chatService.startVoiceCall({
						onTranscript: (index, speaker, text) => {
							if (!current()) {
								return;
							}
							const id = `${call}-${index}`;
							set((s) => ({
								messages: s.messages.some((m) => m.id === id)
									? s.messages.map((m) =>
											m.id === id ? { ...m, content: text } : m,
										)
									: [...s.messages, { id, role: speaker, content: text }],
							}));
						},
						onReady: () => {
							if (current()) {
								closeOpenCards();
							}
						},
						onEnd: (failed) => {
							settle();
							void queryClient.invalidateQueries({ queryKey: ["profile"] });
							onEnd(failed);
						},
					});
					// pending until the call is saved, so newChat waits for it however the call was hung up
					const hangUp = () =>
						(ending ??= stop().finally(() => {
							settle();
							void queryClient.invalidateQueries({ queryKey: ["profile"] });
						}));
					if (!current()) {
						void hangUp();
						onEnd(false);
						return async () => {};
					}
					end = () => {
						if (!ending) {
							onEnd(false);
						}
						return hangUp();
					};
					endCall = end;
					return hangUp;
				},

				clearError: () => set({ error: null }),

				newChat: async () => {
					conversation++;
					set({ messages: [], isLoading: true, error: null });
					try {
						// the server rejects the call's transcript once the conversation is closed
						await endCall?.();
						await chatService.newChat();
						// the greeting only opens the user's first chat
						await queryClient.cancelQueries({
							queryKey: CHAT_GREETING_QUERY_KEY,
						});
						void queryClient.invalidateQueries({
							queryKey: CHAT_GREETING_QUERY_KEY,
						});
						set({ isLoading: false, error: null });
					} catch (e) {
						set({
							isLoading: false,
							error:
								e instanceof Error ? e.message : "Failed to start new chat",
						});
					}
				},

				reset: () => {
					// on logout: a call still open would write its late transcripts back to session storage
					conversation++;
					void endCall?.();
					set({ messages: [], isLoading: false, error: null });
				},
			};
		},
		{
			name: "beyond-forms-chat",
			storage: createJSONStorage(() => createZustandStorage("session")),
			partialize: (state) => ({ messages: state.messages }),
			// cards stored before version 2 can't be answered: they lack their interrupt
			version: 2,
		},
	),
);

useAuthStore.subscribe((state, prevState) => {
	if (prevState.token !== null && state.token === null) {
		useChatStore.getState().reset();
	}
});
