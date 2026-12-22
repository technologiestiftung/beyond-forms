import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ChatGreeting } from "./ChatGreeting";

vi.mock("framer-motion", () => ({ useReducedMotion: () => false }));

describe("ChatGreeting", () => {
	it("offers to start once the greeting is written", () => {
		const onStart = vi.fn();
		render(<ChatGreeting text="Hallo" stream={false} onStart={onStart} />);

		fireEvent.click(screen.getByRole("button", { name: "start" }));

		expect(onStart).toHaveBeenCalledOnce();
	});

	it("waits with the button until the greeting is streamed", async () => {
		render(
			<ChatGreeting text="Hallo, ich bin Klaro" stream onStart={vi.fn()} />,
		);

		expect(screen.queryByRole("button")).toBeNull();
		expect(await screen.findByRole("button", { name: "start" })).toBeVisible();
	});
});
