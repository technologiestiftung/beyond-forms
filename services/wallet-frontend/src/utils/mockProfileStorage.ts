/**
 * Returns the localStorage key used to store the mock profile data.
 * Kept free of app imports, so the Playwright specs can use it too.
 */
export function getMockProfileStorageKey(phoneNumber?: string): string {
	const suffix = phoneNumber || "default";
	return `beyond-forms-mock-profile-${suffix}`;
}
