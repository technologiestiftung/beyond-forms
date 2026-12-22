import { readFileSync } from "node:fs";
import { test, expect, type Page } from "@playwright/test";
import {
	ensureAuthenticatedSession,
	generateRandomTestPhoneNumber,
	isRemoteEnvironment,
} from "./helpers/auth";

/**
 * A new user enters Helmut's demo data using only the wizard: the section wizards and the generic form
 * sections, in the order the form logic (`/application/wizard`) picks, until no field is open.
 */
const helmut = JSON.parse(
	readFileSync(
		new URL("../../../demo/personas/helmut.json", import.meta.url),
		"utf8",
	),
).profile as Record<string, unknown> & {
	income_entries: { income_type: string; monthly_amount: number }[];
	asset_entries: { asset_type: string; amount: number }[];
};

const assetKey = (assetType: string) =>
	`asset_${assetType.toLowerCase().replaceAll(" ", "_").replaceAll("-", "_")}`;

/** The income lines a card asks, with a person's amounts from the persona; a line they don't have is 0. */
const incomeAnswers = (personSortOrder?: number) =>
	Object.fromEntries(
		[
			"Old-Age Pension",
			"Reduced Earning Capacity Pension",
			"Survivor Pension",
			"Employment",
			"Other Self-Employment",
			"Health Insurance Benefits",
			"Alimony",
			"Rental and Leasing",
		].map((type) => [
			type.toLowerCase().replaceAll(" ", "_").replaceAll("-", "_"),
			(
				helmut.income_entries as {
					income_type: string;
					monthly_amount: number;
					person_sort_order?: number;
				}[]
			).find(
				(row) =>
					row.income_type === type && row.person_sort_order === personSortOrder,
			)?.monthly_amount ?? 0,
		]),
	);

/** Helmut's answer to a generic card input, by its key. */
const helmutAnswers: Record<string, unknown> = {
	...helmut,
	...incomeAnswers(),
	...Object.fromEntries(
		helmut.asset_entries.map((row) => [assetKey(row.asset_type), row.amount]),
	),
};

const next = (page: Page) =>
	page
		.getByRole("button", {
			name: /^(Weiter|Speichern und weiter|Geschafft!|Fertigstellen|Abschnitt abschließen)$/,
		})
		.click();

const income = (type: string) =>
	String(
		helmut.income_entries.find(
			(row) => row.income_type === type && !("person_sort_order" in row),
		)?.monthly_amount ?? 0,
	);

const ingrid = {
	...(helmut as unknown as { associated_persons: Record<string, unknown>[] })
		.associated_persons[0],
	...incomeAnswers(0),
};

/** Answers one card of a generic form section with Helmut's values, or his wife Ingrid's. */
async function answerCard(page: Page) {
	const card = page.locator('form[data-testid^="chat-card-"]');
	await expect(card).toBeVisible();
	const aboutPartner = (
		await card.locator("p").first().textContent()
	)?.includes("Partner");
	const answers = aboutPartner ? ingrid : helmutAnswers;
	for (const input of await card
		.locator('[data-testid^="field-chat-card-wizard-"]')
		.all()) {
		const testId = (await input.getAttribute("data-testid")) ?? "";
		const key = testId.replace(/^field-chat-card-wizard-[a-z_]+?-/, "");
		const [, field, kind] =
			/^(.*)-(input|select)$/.exec(key) ?? ([] as string[]);
		const value = answers[field];
		expect(value, `Helmut has no answer for ${field}`).not.toBeUndefined();
		if (kind === "select") {
			await input.selectOption(String(value));
		} else {
			await input.fill(String(value));
		}
	}
	for (const group of await card.getByRole("radiogroup").all()) {
		const option = group.locator('[data-testid^="chat-card-"]').first();
		const testId = (await option.getAttribute("data-testid")) ?? "";
		const field = Object.keys(answers).find((key) =>
			testId.startsWith(`chat-card-${key}-`),
		);
		expect(field, `no answer for ${testId}`).toBeDefined();
		await group
			.getByTestId(`chat-card-${field}-${String(answers[field as string])}`)
			.click();
	}
	await card.getByRole("button").last().click();
}

type Handler = (page: Page) => Promise<void>;

const fillAndNext =
	(fields: Record<string, string>): Handler =>
	async (page) => {
		for (const [label, value] of Object.entries(fields)) {
			await page.getByRole("textbox", { name: label }).fill(value);
		}
		await next(page);
	};

const fillIds =
	(fields: Record<string, unknown>): Handler =>
	async (page) => {
		for (const [id, value] of Object.entries(fields)) {
			await page.locator(`#${id}`).fill(String(value));
		}
		await next(page);
	};

const choose =
	(testId: string, thenNext = true): Handler =>
	async (page) => {
		await page.getByTestId(testId).click();
		if (thenNext) {
			await next(page);
		}
	};

/** The section wizards' pages, by their heading. */
const PAGES: Record<string, Handler> = {
	"Wie ist Dein voller Name?": fillAndNext({
		"Vorname eingeben": String(helmut.first_name),
		"Nachname eingeben": String(helmut.last_name),
	}),
	"Wann und wo bist Du geboren?": async (page) => {
		await page.locator('input[type="date"]').fill(String(helmut.date_of_birth));
		await fillAndNext({ "Geburtsort eingeben": String(helmut.place_of_birth) })(
			page,
		);
	},
	"Welches Geschlecht möchtest Du angeben?": choose(
		`about-me-option-${helmut.legal_gender}`,
		false,
	),
	"Wie lautet Deine aktuelle Wohnadresse?": async (page) => {
		await page
			.locator("#address-search-input")
			.fill(
				`${helmut.street} ${helmut.house_number}, ${helmut.zip_code} ${helmut.city}`,
			);
		await next(page);
	},
	"Was trifft auf Dich zu?": choose("about-me-option-german"),

	"Wirst Du betreut oder hast Du einen Beistand?": choose(
		"household-option-none",
	),
	"Bist Du aus deinem Land vertrieben?": choose("household-option-no"),
	"Welche dieser Versicherungen hast Du?": async (page) => {
		await page.getByTestId("household-option-social").click();
		await page
			.locator("select")
			.first()
			.selectOption(String(helmut.social_security_type));
		await page.getByTestId("household-option-health").click();
		await page
			.locator("select")
			.last()
			.selectOption(String(helmut.health_insurance_status));
		await next(page);
	},
	"Wie viele Personen leben in Deinem Haushalt?": async (page) => {
		await page
			.locator('input[type="number"]')
			.fill(String(helmut.persons_in_household_count));
		await next(page);
	},
	"Wie ist Dein Familienstand?": async (page) => {
		await page.getByTestId(`household-option-${helmut.marital_status}`).click();
		await page.locator("#married-since").fill(String(helmut.married_since));
		await next(page);
	},

	"Wartest Du im Moment auf eine Bewilligung für eine Sozialhilfeleistung?":
		choose("option-card-no"),
	"Hast Du in den letzten zwei Jahren vor dem heutigen Tag Sozialleistungen erhalten?":
		async (page) => {
			await page.getByTestId("option-card-yes").click();
			await page
				.locator("#prev-benefits-start")
				.fill(String(helmut.previous_benefits_start_date));
			await page
				.locator("#prev-benefits-end")
				.fill(String(helmut.previous_benefits_end_date));
			await page
				.locator("#prev-benefits-office")
				.fill(String(helmut.previous_benefits_authority));
			await page
				.locator("#prev-benefits-ref")
				.fill(String(helmut.previous_benefits_ref_no));
			await next(page);
		},
	"Beziehst Du eine Rente?": async (page) => {
		await page.getByTestId("option-card-retirement").click();
		await page
			.locator("#pension-amount-retirement")
			.fill(income("Old-Age Pension"));
		await next(page);
	},
	"Wie ist Deine Erwerbssituation?": choose("option-card-no_employment"),
	"Hast Du weitere regelmäßige Einnahmen?": choose(
		"option-card-no_other_income",
	),
	"Erwartest Du in nächster Zeit eine größere einmalige Zahlung?":
		choose("option-card-no"),
	"Wie lautet Deine Bankverbindung?": async (page) => {
		await page.locator("#account-holder").fill(String(helmut.account_holder));
		await page.locator("#bank-name").fill(String(helmut.bank_name));
		await page.locator("#iban").fill(String(helmut.iban));
		await next(page);
	},

	"Bist Du pflegebedürftig?": choose("health-option-care-no"),
	"Wohnst Du in einer vollstationären Pflegeeinrichtung?": choose(
		"health-option-inpatient-no",
	),
	"Wie schätzt Du Deine Erwerbsfähigkeit ein?": choose(
		"health-option-work-fully",
	),
	"Benötigst Du aus medizinischen Gründen eine kostenaufwändige Ernährung?":
		choose("health-option-nutrition-no"),
	"Besitzt Du einen offiziellen Behindertenausweis?": choose(
		"health-option-disability-no",
	),

	"Wie wohnst Du zurzeit?": choose(
		`housing-option-${helmut.accomodation_type}`,
	),
	"Bist Du Haupt- oder Untermieter?": async (page) => {
		await page.getByTestId(`housing-option-${helmut.tenancy_status}`).click();
		// the page asks only a subtenant for the landlord; the housing section asks a main tenant
		await next(page);
	},
	"Vermietest Du Zimmer unter?": choose("housing-option-sublet-no"),
	"Hast Du Mietschulden?": async (page) => {
		// the form asks until when the rent is paid; the page asks it with the arrears
		await page.getByTestId("housing-option-arrears-yes").click();
		await page.locator("#rentPaidUntil").fill(String(helmut.rent_paid_until));
		await page.locator("#rentPaidUntil").blur();
		await next(page);
	},
	"Wie hoch sind Deine monatlichen Wohnkosten?": fillIds({
		rentTotal: helmut.rent_total,
		heatingCosts: helmut.heating_costs,
		hotWaterCosts: helmut.hot_water_costs,
		cableTvCosts: helmut.cable_tv_costs,
	}),
	"Wie groß ist Deine Wohnung/Haus?": fillIds({
		livingArea: helmut.living_area,
		numberOfRooms: helmut.number_of_rooms,
	}),
	"Wie wird Deine Wohnung beheizt?": choose(
		`housing-option-heating-${helmut.heating_type}`,
	),
};

/** What changes once a step is done: the page, its heading or the card's questions. */
const signature = async (page: Page) =>
	[
		new URL(page.url()).pathname,
		await page.locator("main h1").first().textContent(),
		...(await page
			.locator('form[data-testid^="chat-card-"] p')
			.allTextContents()),
		...(await page
			.locator('[data-testid^="field-chat-card-wizard-"], [role="radiogroup"]')
			.evaluateAll((elements) =>
				elements.map(
					(e) => e.getAttribute("data-testid") ?? e.getAttribute("aria-label"),
				),
			)),
	].join("|");

/** A form section's page is ready with an enabled card, unless it moves on because nothing is left to ask. */
async function cardReady(page: Page, url: string): Promise<boolean> {
	const ready = page.locator(
		'form[data-testid^="chat-card-"] fieldset:not([disabled])',
	);
	const left = () => new URL(page.url()).pathname !== url;
	await expect.poll(async () => left() || (await ready.count()) > 0).toBe(true);
	return !left();
}

/** A section wizard's page, once its loading heading gave way to its question. */
async function sectionPage(page: Page): Promise<[string, Handler | undefined]> {
	const heading = async () =>
		(await page.locator("main h1").first().textContent())?.trim() ?? "";
	await expect
		.poll(async () => (await heading()) in PAGES, { timeout: 15000 })
		.toBe(true)
		.catch(() => undefined);
	const text = await heading();
	return [text, PAGES[text]];
}

async function step(page: Page): Promise<boolean> {
	await page.waitForLoadState("networkidle");
	const url = new URL(page.url()).pathname;
	if (url.endsWith("/application/overview")) {
		return false;
	}
	let handler: Handler | undefined = answerCard;
	if (url.includes("/application/form/")) {
		if (!(await cardReady(page, url))) {
			return true;
		}
	} else {
		const [heading, pageHandler] = await sectionPage(page);
		if (!pageHandler) {
			throw new Error(
				`No handler for ${url} "${heading}":\n${await page.locator("main").ariaSnapshot()}`,
			);
		}
		handler = pageHandler;
	}
	const before = await signature(page);
	await handler(page);
	await expect
		.poll(() => signature(page), { message: `stuck on ${before}` })
		.not.toBe(before);
	return true;
}

test.use({ actionTimeout: 15000 });

test("Helmut fills in all but his ID card's details with the wizard alone", async ({
	page,
	baseURL,
}) => {
	test.skip(
		!isRemoteEnvironment(baseURL),
		"needs the real backend and its form logic",
	);
	test.setTimeout(300000);
	await ensureAuthenticatedSession(
		page,
		baseURL,
		generateRandomTestPhoneNumber(),
	);

	await page.goto("/dashboard/application/overview");
	await page.getByTestId("continue-wizard-button").click();
	await expect(page).not.toHaveURL(/\/overview$/);

	for (let steps = 0; await step(page); steps++) {
		expect(steps, "the wizard should end").toBeLessThan(150);
	}

	const state = await page.evaluate(async () => {
		const token = JSON.parse(
			window.sessionStorage.getItem("beyond-forms-auth-session") ?? "{}",
		)?.state?.token;
		const response = await fetch("/api/application/wizard", {
			headers: { Authorization: `Bearer ${token}` },
		});
		return response.json();
	});
	// these come from the uploaded ID cards, which the wizard leaves to the upload
	expect(state.missing_fields).toEqual([
		"personal_details -> applicant -> id_document_issuing_authority",
		"personal_details -> applicant -> id_document_valid_until",
		"personal_details -> partner -> id_document_issuing_authority",
		"personal_details -> partner -> id_document_valid_until",
	]);
});
