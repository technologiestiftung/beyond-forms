import React, { useEffect, useMemo, useState } from "react";
import { useReducedMotion } from "framer-motion";
import { useTranslation } from "react-i18next";
import { ChatMessage } from "./ChatMessage";

const WORD_DELAY_MS = 30;

export const ChatGreeting: React.FC<{
	text: string;
	stream: boolean;
	/** Offers the start button once the greeting is written. */
	onStart?: () => void;
	disabled?: boolean;
}> = ({ text, stream, onStart, disabled = false }) => {
	const { t } = useTranslation("chat");
	const reduceMotion = useReducedMotion();
	const words = useMemo(() => text.split(/(?<=\s)/), [text]);
	const [shown, setShown] = useState(
		stream && !reduceMotion ? 1 : words.length,
	);

	useEffect(() => {
		const timer =
			shown < words.length
				? setTimeout(() => setShown((n) => n + 1), WORD_DELAY_MS)
				: undefined;
		return () => clearTimeout(timer);
	}, [shown, words.length]);

	let content = words.slice(0, shown).join("");
	// close bold that is still being revealed, so its asterisks never show
	if ((content.match(/\*\*/g) ?? []).length % 2 === 1) {
		content = `${content.trimEnd()}**`;
	}

	return (
		<div className="flex flex-col gap-3">
			<ChatMessage
				message={{ id: "greeting", role: "assistant", content }}
				className="markdown-container--greeting"
			/>
			{onStart && shown >= words.length && (
				<button
					type="button"
					disabled={disabled}
					onClick={onStart}
					className="w-fit rounded-full bg-primary-green-500 px-5 py-2.5 text-[14px] font-bold text-primary-blue-500 cursor-pointer hover:bg-primary-green-500/85 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
				>
					{t("start")}
				</button>
			)}
		</div>
	);
};
