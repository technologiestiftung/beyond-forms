import React, { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { chatService } from "../../services/chat";
import {
	CHAT_GREETING_QUERY_KEY,
	useChatStore,
} from "../../store/useChatStore";
import * as Icons from "../ui/Icons";
import { ChatForm } from "./ChatForm";
import { ChatMessage } from "./ChatMessage";
import { ChatGreeting } from "./ChatGreeting";
import { ChatCard } from "./ChatCard";
import { ChatTypingIndicator } from "./ChatTypingIndicator";
import { ChatErrorMessage } from "./ChatErrorMessage";
import { ChatHistory } from "./ChatHistory";
import { useIsDesktop } from "../../hooks/useIsDesktop";

interface ChatPanelProps {
	onClose: () => void;
	className?: string;
}

/**
 * The chat itself: header, conversation and composer. It is wrapped by the
 * mobile bottom sheet and rendered inline in the content area on desktop.
 */
export const ChatPanel: React.FC<ChatPanelProps> = ({
	onClose,
	className = "",
}) => {
	const { t } = useTranslation("chat");
	const isDesktop = useIsDesktop();
	const messages = useChatStore((s) => s.messages);
	const isLoading = useChatStore((s) => s.isLoading);
	const error = useChatStore((s) => s.error);
	const sendMessage = useChatStore((s) => s.sendMessage);
	const answerCard = useChatStore((s) => s.answerCard);
	const newChat = useChatStore((s) => s.newChat);
	const [showChatHistory, setShowChatHistory] = useState(false);
	const messagesRef = useRef<HTMLDivElement>(null);
	const contentRef = useRef<HTMLDivElement>(null);
	// follows new content until the user scrolls up
	const pinnedRef = useRef(true);
	// last seen scrollTop, synced after our own scrolls so only the user's count as "up"
	const lastTopRef = useRef(0);

	// Desktop keeps the conversation in view and opens history beside it.
	const showsSideHistory = isDesktop && showChatHistory;
	const showsInlineHistory = !isDesktop && showChatHistory;

	const scrollToBottom = useCallback(() => {
		pinnedRef.current = true;
		const el = messagesRef.current;
		if (el) {
			el.scrollTo({ top: el.scrollHeight });
			lastTopRef.current = el.scrollTop;
		}
	}, []);

	const submitUserMessage = useCallback(
		(text: string) => {
			scrollToBottom();
			void sendMessage(text);
		},
		[sendMessage, scrollToBottom],
	);

	// the server opens the user's first chat with it
	const greeting = useQuery({
		queryKey: CHAT_GREETING_QUERY_KEY,
		queryFn: () => chatService.greeting(),
		staleTime: Infinity,
	});

	useEffect(() => {
		const el = messagesRef.current;
		const content = contentRef.current;
		if (showsInlineHistory || !el || !content) {
			return undefined;
		}
		pinnedRef.current = true;
		lastTopRef.current = el.scrollTop;

		const onScroll = () => {
			// a few px of slack for fractional scroll positions when zoomed
			if (el.scrollHeight - el.scrollTop - el.clientHeight < 4) {
				pinnedRef.current = true;
			} else if (el.scrollTop < lastTopRef.current) {
				// only the user scrolls up: following new content only scrolls down
				pinnedRef.current = false;
			}
			lastTopRef.current = el.scrollTop;
		};

		const observer = new ResizeObserver(() => {
			if (pinnedRef.current) {
				el.scrollTop = el.scrollHeight;
				lastTopRef.current = el.scrollTop;
			}
		});
		observer.observe(content);
		observer.observe(el);
		el.addEventListener("scroll", onScroll, { passive: true });
		return () => {
			observer.disconnect();
			el.removeEventListener("scroll", onScroll);
		};
	}, [showsInlineHistory]);

	return (
		<div data-testid="chat-panel" className="flex min-h-0 flex-1 gap-5">
			<div className={`flex min-h-0 flex-1 flex-col ${className}`}>
				<div className="flex items-center justify-between px-6 py-3 shrink-0">
					<h2 className="text-[20px] font-bold text-brand-black leading-[30px]">
						{showsInlineHistory ? t("history.title") : t("title")}
					</h2>
					<div className="flex items-center gap-2">
						<button
							type="button"
							onClick={() => {
								setShowChatHistory(false);
								void newChat();
							}}
							className="size-8 flex items-center justify-center rounded-full bg-transparent hover:bg-brand-bg transition-colors cursor-pointer"
							aria-label={t("new_chat")}
							title={t("new_chat")}
							data-testid="new-chat-button"
						>
							<Icons.PlusIcon className="size-5 text-brand-black" />
						</button>
						<button
							type="button"
							onClick={() => setShowChatHistory((v) => !v)}
							className="size-8 flex items-center justify-center rounded-full bg-transparent hover:bg-brand-bg transition-colors cursor-pointer"
							aria-pressed={showChatHistory}
							aria-label={
								showChatHistory ? t("history.hide") : t("history.show")
							}
							data-testid="chat-history-button"
						>
							<Icons.HistoryIcon className="size-5 text-brand-black" />
						</button>
						<button
							type="button"
							onClick={() => {
								setShowChatHistory(false);
								onClose();
							}}
							className="size-8 flex items-center justify-center rounded-full bg-transparent hover:bg-brand-bg transition-colors cursor-pointer"
							aria-label={t("close")}
						>
							<Icons.XIcon className="size-5 text-brand-black" />
						</button>
					</div>
				</div>

				{showsInlineHistory ? (
					<ChatHistory closeChatHistory={() => setShowChatHistory(false)} />
				) : (
					<>
						<div
							ref={messagesRef}
							className="min-h-0 flex-1 overflow-y-auto px-5 py-6"
							data-testid="chat-message-list"
						>
							<div ref={contentRef} className="flex flex-col gap-6">
								{greeting.isPending && <ChatTypingIndicator />}
								{greeting.data && !greeting.isFetching && (
									// a new key once the chat starts, so a new chat streams it again
									<ChatGreeting
										key={messages.length === 0 ? "new" : "started"}
										text={greeting.data}
										stream={messages.length === 0}
										onStart={
											messages.length === 0
												? () => submitUserMessage(t("start"))
												: undefined
										}
										disabled={isLoading}
									/>
								)}

								{messages.map((msg) => {
									if (msg.role === "card") {
										return (
											<ChatCard
												key={msg.id}
												message={msg}
												disabled={isLoading}
												onSubmit={(values) => {
													scrollToBottom();
													void answerCard(msg.toolCallId, values);
												}}
											/>
										);
									}
									if (
										msg.role === "assistant" &&
										msg.content === "" &&
										isLoading
									) {
										return <ChatTypingIndicator key={msg.id} />;
									}
									if (msg.role === "assistant" && msg.content === "") {
										return null;
									}
									return <ChatMessage key={msg.id} message={msg} />;
								})}

								{error && <ChatErrorMessage />}
							</div>
						</div>
						<ChatForm submitUserMessage={submitUserMessage} />
					</>
				)}
			</div>

			{showsSideHistory && (
				<aside
					data-testid="chat-history-panel"
					aria-label={t("history.title")}
					className="flex w-[320px] shrink-0 min-h-0 flex-col overflow-hidden rounded-2xl border border-brand-border-subtle bg-white shadow-cards"
				>
					<div className="flex items-center justify-between px-6 py-3 shrink-0">
						<h2 className="text-[20px] font-bold text-brand-black leading-[30px]">
							{t("history.title")}
						</h2>
						<button
							type="button"
							onClick={() => setShowChatHistory(false)}
							className="size-8 flex items-center justify-center rounded-full bg-transparent hover:bg-brand-bg transition-colors cursor-pointer"
							aria-label={t("history.hide")}
						>
							<Icons.XIcon className="size-5 text-brand-black" />
						</button>
					</div>

					<ChatHistory
						closeChatHistory={() => setShowChatHistory(false)}
						showBackToChat={false}
					/>
				</aside>
			)}
		</div>
	);
};
