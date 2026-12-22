import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { DateOfBirthCard } from "./DateOfBirthCard";

vi.mock("react-i18next", () => ({
	useTranslation: () => ({
		t: (key: string, options?: { defaultValue?: string }) =>
			options?.defaultValue ?? key,
	}),
}));

describe("DateOfBirthCard", () => {
	it("maintains a stable flex-grow and justify-between container structure to prevent button jump", () => {
		const onChangeMock = vi.fn();
		const onClearMock = vi.fn();
		const onNextMock = vi.fn();

		const { rerender } = render(
			<DateOfBirthCard
				id="dateOfBirth"
				question="Wann bist du geboren?"
				category="Geburtsdatum"
				value={undefined}
				onChange={onChangeMock}
				onClear={onClearMock}
				onNext={onNextMock}
			/>,
		);

		const card = screen.getByTestId("question-card");
		// Verify resilient structural classes are present to prevent button jump
		expect(card).toHaveClass(
			"flex",
			"flex-col",
			"justify-between",
			"flex-grow",
		);

		// Initial state: Next button is disabled
		const nextBtn = screen.getByTestId("next-button");
		expect(nextBtn).toBeDisabled();

		// Simulate entering a valid date
		fireEvent.change(screen.getByTestId("dob-day-input"), {
			target: { value: "20" },
		});
		fireEvent.change(screen.getByTestId("dob-month-input"), {
			target: { value: "1" },
		});
		fireEvent.change(screen.getByTestId("dob-year-input"), {
			target: { value: "1959" },
		});
		expect(onChangeMock).toHaveBeenCalledWith("1959-01-20");

		// Re-render with selected value
		rerender(
			<DateOfBirthCard
				id="dateOfBirth"
				question="Wann bist du geboren?"
				category="Geburtsdatum"
				value="1959-01-20"
				onChange={onChangeMock}
				onClear={onClearMock}
				onNext={onNextMock}
			/>,
		);

		// Next button should now be enabled without losing structural layout integrity
		expect(nextBtn).toBeEnabled();
		expect(card).toHaveClass(
			"flex",
			"flex-col",
			"justify-between",
			"flex-grow",
		);
	});

	it("rejects dates that do not exist", () => {
		const onChangeMock = vi.fn();
		const onClearMock = vi.fn();

		render(
			<DateOfBirthCard
				id="dateOfBirth"
				question="Wann bist du geboren?"
				category="Geburtsdatum"
				onChange={onChangeMock}
				onClear={onClearMock}
				onNext={vi.fn()}
			/>,
		);

		fireEvent.change(screen.getByTestId("dob-day-input"), {
			target: { value: "31" },
		});
		fireEvent.change(screen.getByTestId("dob-month-input"), {
			target: { value: "02" },
		});
		fireEvent.change(screen.getByTestId("dob-year-input"), {
			target: { value: "1990" },
		});

		expect(onChangeMock).not.toHaveBeenCalled();
		expect(onClearMock).toHaveBeenCalled();
		expect(screen.getByRole("alert")).toBeInTheDocument();
	});
});
