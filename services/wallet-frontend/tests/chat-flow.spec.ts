import { test, expect } from "@playwright/test";
import {
	ensureAuthenticatedSession,
	generateRandomTestPhoneNumber,
} from "./helpers/auth";

test.describe("Chat Overall Flow (MVP Verification Suite)", () => {
	test.use({ viewport: { width: 393, height: 852 } });

	test("should send a message, get a reply, and allow resetting chat sessions via [+] button", async ({
		page,
		baseURL,
	}) => {
		test.setTimeout(120000);

		// Step 1 & 2: Authenticate session
		const phoneNumber = generateRandomTestPhoneNumber();
		await ensureAuthenticatedSession(page, baseURL, phoneNumber);
		await page.goto("/dashboard");

		// Step 3: Open chat, send a message, get a reply
		await page.getByTestId("nav-chat-button").click();
		await expect(page.locator('[role="dialog"]')).toBeVisible();
		const greeting = page.getByRole("heading", { name: /ich bin Klaro/ });
		await expect(greeting).toBeVisible(); // a new user's first chat

		const chatInput = page.getByTestId("chat-input");
		await chatInput.fill("Hallo, kannst du mir bitte meine Rente erklären?");
		await page.getByTestId("chat-send").click();

		await expect(
			page.locator('[data-role="assistant"]:not([data-message-id="greeting"])'),
		).toBeVisible({ timeout: 15000 });

		// Step 4: Verify Reset Session [+] button
		await page.getByTestId("new-chat-button").click();
		await page.waitForTimeout(1000); // Allow store reset to propagate
		const childrenAfterReset = page.locator(
			'[data-testid="chat-message-list"] > div > div',
		);
		expect(await childrenAfterReset.count()).toBe(0); // greeted only in the first chat
		await expect(greeting).not.toBeVisible();

		// Step 5: Verify History
		await page.getByTestId("chat-history-button").click();
		await expect(page.getByTestId("chat-history-placeholder")).toBeVisible();
	});
});
