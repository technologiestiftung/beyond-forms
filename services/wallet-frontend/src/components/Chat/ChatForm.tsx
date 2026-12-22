import React, { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useChatStore } from "../../store/useChatStore";
import * as Icons from "../ui/Icons";
import { AppRoutes } from "../../constants/routes";
import { useNavigate } from "react-router-dom";
import { useUIStore } from "../../store/useUIStore";
import { chatService } from "../../services/chat";

interface ChatFormProps {
	submitUserMessage: (text: string) => void;
}

export const ChatForm: React.FC<ChatFormProps> = ({ submitUserMessage }) => {
	const { t } = useTranslation("chat");
	const isLoading = useChatStore((s) => s.isLoading);
	const [inputValue, setInputValue] = useState("");
	const closeChat = useUIStore((s) => s.closeChat);
	const stopRecording = useRef<(() => void) | null>(null);
	// input text before the utterance currently being transcribed
	const committed = useRef("");
	// bumped on submit, manual edit, unmount and each new start so callbacks of an old session are ignored
	const session = useRef(0);
	const startingRef = useRef(false);
	const [starting, setStarting] = useState(false);
	const [recording, setRecording] = useState(false);
	const [micError, setMicError] = useState(false);
	const startVoiceCall = useChatStore((s) => s.startVoiceCall);
	const hangUp = useRef<(() => Promise<void>) | null>(null);
	const unmounted = useRef(false);
	const [call, setCall] = useState<"off" | "starting" | "on" | "ending">("off");
	const [callError, setCallError] = useState(false);

	const stop = () => {
		stopRecording.current?.();
		stopRecording.current = null;
		setRecording(false);
	};

	const toggleRecording = async () => {
		if (stopRecording.current) {
			stop();
			return;
		}
		if (startingRef.current) {
			return;
		}
		startingRef.current = true;
		setStarting(true);
		const id = ++session.current;
		const active = () => session.current === id;
		setMicError(false);
		try {
			committed.current =
				inputValue && !inputValue.endsWith(" ") ? `${inputValue} ` : inputValue;
			const stopSession = await chatService.startTranscription(
				(utterance, final) => {
					if (!active()) {
						return;
					}
					setInputValue(committed.current + utterance);
					if (final) {
						committed.current += `${utterance} `;
					}
				},
				(failed) => {
					if (active()) {
						session.current++;
						setStarting(false);
						stop();
						setMicError(failed);
					}
				},
			);
			if (!active()) {
				stopSession();
				return;
			}
			stopRecording.current = stopSession;
			setRecording(true);
		} catch {
			if (active()) {
				setMicError(true);
			}
		} finally {
			startingRef.current = false;
			if (active()) {
				setStarting(false);
			}
		}
	};

	const toggleCall = async () => {
		if (hangUp.current) {
			const end = hangUp.current;
			hangUp.current = null;
			// text stays locked until the call is saved, or a reply would miss the spoken turns
			setCall("ending");
			await end();
			if (!unmounted.current) {
				setCall("off");
			}
			return;
		}
		session.current++;
		setStarting(false);
		stop();
		setCall("starting");
		setCallError(false);
		let ended = false;
		try {
			const end = await startVoiceCall((failed) => {
				ended = true;
				hangUp.current = null;
				setCall("off");
				setCallError(failed);
			});
			if (unmounted.current) {
				void end();
			} else if (!ended) {
				hangUp.current = end;
				setCall("on");
			}
		} catch {
			if (!unmounted.current) {
				setCall("off");
				setCallError(true);
			}
		}
	};

	useEffect(
		() => () => {
			session.current++;
			stopRecording.current?.();
		},
		[],
	);

	useEffect(() => {
		unmounted.current = false;
		return () => {
			unmounted.current = true;
			void hangUp.current?.();
		};
	}, []);

	const textarea = useRef<HTMLTextAreaElement>(null);
	useEffect(() => {
		const el = textarea.current;
		if (el) {
			el.style.height = "auto";
			// scrollHeight leaves out the border, which border-box height includes
			el.style.height = `${el.scrollHeight + el.offsetHeight - el.clientHeight}px`;
			if (recording) {
				el.scrollTop = el.scrollHeight;
			}
		}
	}, [inputValue, recording]);

	const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
		if (recording || starting) {
			return;
		}
		session.current++;
		setInputValue(e.target.value);
	};

	const handleSubmit = (e: React.FormEvent) => {
		e.preventDefault();
		const text = inputValue.trim();
		if (!text) {
			return;
		}
		session.current++;
		setStarting(false);
		stop();
		submitUserMessage(text);
		setInputValue("");
	};

	const navigate = useNavigate();

	const handleNavigation = () => {
		navigate(AppRoutes.ProfilePersonalDataUpload);
		closeChat();
	};

	return (
		<div className="bg-white border-t border-brand-border-subtle px-5 py-4 shrink-0">
			<form onSubmit={handleSubmit} className="flex gap-2 items-end">
				<button
					type="button"
					onClick={handleNavigation}
					className="size-12 flex items-center justify-center bg-primary-blue-500 rounded-full text-white disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed hover:bg-primary-blue-500/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary-blue-500 transition-colors shrink-0"
					aria-label={t("upload")}
				>
					<Icons.PaperclipIcon className="size-5" />
				</button>
				<textarea
					ref={textarea}
					rows={1}
					readOnly={recording || starting}
					name="message"
					value={inputValue}
					onChange={handleInputChange}
					onKeyDown={(e) => {
						if (
							e.key === "Enter" &&
							!e.shiftKey &&
							!e.nativeEvent.isComposing
						) {
							handleSubmit(e);
						}
					}}
					placeholder={t("input_placeholder")}
					aria-label={t("input_placeholder")}
					autoComplete="off"
					disabled={isLoading || call !== "off"}
					data-testid="chat-input"
					className="flex-1 min-w-0 min-h-12 max-h-36 py-3 px-4 resize-none bg-white border border-brand-border-subtle rounded-2xl text-body text-brand-black placeholder:text-brand-black/70 outline-none focus:border-brand-primary transition-colors disabled:opacity-60"
				/>
				<button
					type="button"
					onClick={toggleRecording}
					disabled={call !== "off"}
					data-testid="chat-mic"
					className={`size-12 flex items-center justify-center rounded-full text-white disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary-blue-500 transition-colors shrink-0 ${recording ? "bg-red-600 hover:bg-red-600/90 animate-pulse" : "bg-primary-blue-500 hover:bg-primary-blue-500/90"}`}
					aria-label={t(recording ? "stop_recording" : "record")}
					aria-pressed={recording}
				>
					{recording ? (
						<Icons.StopIcon className="size-5" />
					) : (
						<Icons.MicIcon className="size-5" />
					)}
				</button>
				<button
					type="button"
					onClick={toggleCall}
					disabled={
						call === "starting" ||
						call === "ending" ||
						(call === "off" && isLoading)
					}
					data-testid="chat-call"
					className={`size-12 flex items-center justify-center rounded-full text-white disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary-blue-500 transition-colors shrink-0 ${call === "on" ? "bg-red-600 hover:bg-red-600/90" : "bg-primary-blue-500 hover:bg-primary-blue-500/90"}`}
					aria-label={t(call === "on" ? "end_call" : "start_call")}
					aria-pressed={call === "on"}
				>
					{call === "on" ? (
						<Icons.StopIcon className="size-5" />
					) : (
						<Icons.CallIcon className="size-5" />
					)}
				</button>
				<button
					type="submit"
					disabled={!inputValue.trim() || isLoading || call !== "off"}
					data-testid="chat-send"
					className="size-12 flex items-center justify-center bg-primary-blue-500 rounded-full text-white disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed hover:bg-primary-blue-500/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary-blue-500 transition-colors shrink-0"
					aria-label={t("send")}
				>
					{isLoading ? (
						<Icons.LoaderIcon className="size-5 animate-spin" />
					) : (
						<Icons.SendIcon className="size-5" />
					)}
				</button>
			</form>
			{micError && (
				<p role="alert" className="mt-2 text-sm text-red-600">
					{t("transcribe_error")}
				</p>
			)}
			{callError && (
				<p role="alert" className="mt-2 text-sm text-red-600">
					{t("call_error")}
				</p>
			)}
			<p className="mt-2 text-center text-xs text-brand-black/70">
				{t("disclaimer")}
			</p>
		</div>
	);
};
