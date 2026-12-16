import { test, expect } from '@playwright/test';

test.describe('SyncMate Website E2E Suite', () => {
  test('WEB-001: Home / Login page loads cleanly', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/SyncMate/i);
  });

  test('WEB-002: Protected /listings redirects unauthenticated user to /login', async ({ page }) => {
    await page.goto('/listings');
    await expect(page).toHaveURL(/login/);
  });

  test('WEB-003: Registration rejects non-university email domain', async ({ page }) => {
    await page.goto('/register');
    const emailInput = page.locator('input[type="email"]');
    if (await emailInput.count()) {
      await emailInput.fill('student@gmail.com');
      await page.locator('button[type="submit"]').click();
      await expect(page.locator('body')).toContainText(/university|domain|invalid/i);
    }
  });
});
