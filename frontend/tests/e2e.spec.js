import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import path from "node:path";

const BACKEND_DIR = path.resolve(process.cwd(), "..", "backend");
const PYTHON_EXE = path.resolve(process.cwd(), "..", ".venv", "Scripts", "python.exe");
const API_URL = "http://localhost:8000";

function ensureTestAdmin(email, password) {
  const script = `
from sqlalchemy import select
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User

db = SessionLocal()
try:
    user = db.scalar(select(User).where(User.email == "${email}"))
    if user is None:
        user = User(name="E2E Admin", email="${email}", password_hash=hash_password("${password}"), role="admin")
        db.add(user)
    else:
        user.role = "admin"
        user.password_hash = hash_password("${password}")
    db.commit()
finally:
    db.close()
`;
  execFileSync(PYTHON_EXE, ["-c", script], {
    cwd: BACKEND_DIR,
    env: { ...process.env, PYTHONPATH: "." },
  });
}

test.describe("ResolveAI Day 2 E2E Verification", () => {
  test("Protected routes and invalid login handling", async ({ page }) => {
    const consoleErrors = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => consoleErrors.push(err.message));

    await page.goto("/");
    await expect(page).toHaveURL(/\/login$/);

    await page.goto("/issues");
    await expect(page).toHaveURL(/\/login$/);

    const loginResponsePromise = page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/auth/login") &&
        res.request().method() === "POST"
    );
    await page.getByPlaceholder("you@company.com").fill("nonexistent@example.com");
    await page.getByPlaceholder("Enter your password").fill("WrongPass123");
    await page.getByRole("button", { name: "Sign In" }).click();

    const loginResponse = await loginResponsePromise;
    expect(loginResponse.status()).toBe(401);
    await expect(page.getByText("Invalid email or password")).toBeVisible();

    const unexpectedErrors = consoleErrors.filter(
      (e) => !e.includes("401")
    );
    expect(unexpectedErrors).toEqual([]);
  });

  test("Full user flow: register, dashboard, issues, AI workspace, logout, and re-login", async ({
    page,
  }) => {
    const consoleErrors = [];
    const serverErrors = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => consoleErrors.push(err.message));
    page.on("response", (res) => {
      if (res.status() >= 500) serverErrors.push(`${res.status()} ${res.url()}`);
    });

    const uniqueId = Date.now();
    const email = `e2e_user_${uniqueId}@example.com`;
    const password = "E2eUserPass123";
    const issueTitle = `Collection mismatch ${uniqueId}`;
    const chatMessage = `WhatsApp messages failing ${uniqueId}`;

    // 1. Register
    await page.goto("/register");
    const registerPromise = page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/auth/register") &&
        res.request().method() === "POST"
    );
    const autoLoginPromise = page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/auth/login") &&
        res.request().method() === "POST"
    );

    await page.getByPlaceholder("Aarav Sharma").fill("E2E Tester");
    await page.getByPlaceholder("you@company.com").fill(email);
    await page
      .getByPlaceholder("Min 8 chars, include letters & numbers")
      .fill(password);
    await page.getByRole("button", { name: "Create Account" }).click();

    expect((await registerPromise).status()).toBe(201);
    expect((await autoLoginPromise).status()).toBe(200);

    // 2. Dashboard navigation
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText("Welcome, E2E Tester")).toBeVisible();
    await page.screenshot({ path: "test-results/dashboard.png" });

    // 3. Issue creation and listing
    await page.getByRole("link", { name: "Issues" }).click();
    await expect(page).toHaveURL(/\/issues$/);

    await page.getByRole("button", { name: "Create Issue" }).click();
    const createIssuePromise = page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/issues") &&
        res.request().method() === "POST"
    );
    await page
      .getByPlaceholder("Collection dashboard showing incorrect numbers")
      .fill(issueTitle);
    await page
      .getByPlaceholder("Describe the problem in detail...")
      .fill("Expected 10000 but dashboard displays 12000.");
    await page.getByRole("button", { name: "Submit Issue" }).click();

    const createIssueRes = await createIssuePromise;
    expect(createIssueRes.status()).toBe(201);
    await expect(page.getByText(issueTitle).first()).toBeVisible();
    await page.screenshot({ path: "test-results/issues.png" });

    // 4. Conversation creation and message history
    await page.getByRole("link", { name: "AI Workspace" }).click();
    await expect(page).toHaveURL(/\/workspace$/);

    const createConvPromise = page.waitForResponse(
      (res) =>
        res.url().endsWith("/api/v1/conversations") &&
        res.request().method() === "POST"
    );
    const sendMsgPromise = page.waitForResponse(
      (res) =>
        res.url().includes("/messages") && res.request().method() === "POST"
    );

    await page.getByPlaceholder("Describe your problem or answer the question...").fill(chatMessage);
    await page.locator('form button[type="submit"]').click();

    expect((await createConvPromise).status()).toBe(201);
    expect((await sendMsgPromise).status()).toBe(201);

    await expect(page.getByText(chatMessage).first()).toBeVisible();
    await expect(page.getByText("Requirement Completeness")).toBeVisible();
    await expect(page.getByText("Workflow Stage")).toBeVisible();

    // Reload to verify PostgreSQL persistence
    const fetchMsgsPromise = page.waitForResponse(
      (res) =>
        res.url().includes("/messages") && res.request().method() === "GET"
    );
    await page.reload();
    expect((await fetchMsgsPromise).status()).toBe(200);
    await expect(page.getByText(chatMessage).first()).toBeVisible();
    await page.screenshot({ path: "test-results/workspace.png" });

    // 5. Logout and post-logout access restriction
    await page.getByRole("button", { name: "Logout" }).click();
    await expect(page).toHaveURL(/\/login$/);

    await page.goto("/issues");
    await expect(page).toHaveURL(/\/login$/);

    // 6. Re-login and verify dashboard shows persisted issue
    const reloginPromise = page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/auth/login") &&
        res.request().method() === "POST"
    );
    await page.getByPlaceholder("you@company.com").fill(email);
    await page.getByPlaceholder("Enter your password").fill(password);
    await page.getByRole("button", { name: "Sign In" }).click();
    expect((await reloginPromise).status()).toBe(200);

    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText(issueTitle).first()).toBeVisible();

    expect(consoleErrors).toEqual([]);
    expect(serverErrors).toEqual([]);
  });

  test("RBAC: normal user vs controlled admin permissions", async ({
    page,
    request,
  }) => {
    const adminEmail = "e2e_admin@example.com";
    const adminPass = "AdminPass123";
    ensureTestAdmin(adminEmail, adminPass);

    // 1. Register normal user and create an issue
    const userEmail = `e2e_norm_${Date.now()}@example.com`;
    const userPass = "NormalPass123";
    const regRes = await request.post(`${API_URL}/api/v1/auth/register`, {
      data: { name: "Normal User", email: userEmail, password: userPass },
    });
    expect(regRes.status()).toBe(201);

    const userLoginRes = await request.post(`${API_URL}/api/v1/auth/login`, {
      data: { email: userEmail, password: userPass },
    });
    const userToken = (await userLoginRes.json()).access_token;

    // Normal user cannot access /api/v1/users
    const forbiddenUsers = await request.get(`${API_URL}/api/v1/users`, {
      headers: { Authorization: `Bearer ${userToken}` },
    });
    expect(forbiddenUsers.status()).toBe(403);

    const issueRes = await request.post(`${API_URL}/api/v1/issues`, {
      headers: { Authorization: `Bearer ${userToken}` },
      data: {
        title: `RBAC Test Issue ${Date.now()}`,
        description: "Testing admin vs user status update permissions.",
        issue_type: "bug",
        priority: "medium",
      },
    });
    expect(issueRes.status()).toBe(201);
    const createdIssue = await issueRes.json();

    // Normal user in browser does NOT see status dropdown
    await page.goto("/login");
    await page.getByPlaceholder("you@company.com").fill(userEmail);
    await page.getByPlaceholder("Enter your password").fill(userPass);
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/$/);

    await page.getByRole("link", { name: "Issues" }).click();
    await expect(page.getByText(createdIssue.title).first()).toBeVisible();
    await page.getByText(createdIssue.title).first().click();
    await expect(page.locator("div.pt-2 select")).toHaveCount(0);
    await expect(page.getByLabel("Assign Developer")).toHaveCount(0);

    await page.getByRole("button", { name: "Logout" }).click();
    await expect(page).toHaveURL(/\/login$/);

    // 2. Admin logs in, sees status dropdown, and updates issue status
    await page.getByPlaceholder("you@company.com").fill(adminEmail);
    await page.getByPlaceholder("Enter your password").fill(adminPass);
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/$/);

    await page.getByRole("link", { name: "Issues" }).click();
    await expect(page.getByText(createdIssue.title).first()).toBeVisible();
    await page.getByText(createdIssue.title).first().click();

    const statusSelect = page.locator("div.pt-2 select");
    await expect(statusSelect).toBeVisible();
    await expect(page.getByLabel("Assign Developer")).toBeVisible();

    const patchPromise = page.waitForResponse(
      (res) =>
        res.url().includes(`/api/v1/issues/${createdIssue.id}`) &&
        res.request().method() === "PATCH"
    );
    await statusSelect.selectOption("investigating");
    expect((await patchPromise).status()).toBe(200);
    await expect(
      page.locator("div.pt-2 span.font-semibold")
    ).toHaveText("investigating");
  });
});

test("Forgot Password and Reset Password UI flow", async ({ page }) => {
  const uniqueEmail = `reset_e2e_${Date.now()}@example.com`;
  const oldPass = "OldPass123";
  const newPass = "NewPass123";

  // 1. Register user, capture pre-reset JWT, & logout
  await page.goto("/register");
  await page.getByPlaceholder("Aarav Sharma").fill("Reset E2E User");
  await page.getByPlaceholder("you@company.com").fill(uniqueEmail);
  await page.getByPlaceholder("Min 8 chars, include letters & numbers").fill(oldPass);
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page).toHaveURL(/\/$/);
  const preResetToken = await page.evaluate(() =>
    sessionStorage.getItem("resolveai_access_token")
  );
  expect(preResetToken).toBeTruthy();

  await page.getByRole("button", { name: "Logout" }).click();
  await expect(page).toHaveURL(/\/login$/);

  // 2. Navigate to Forgot Password & request reset link
  await page.getByRole("link", { name: "Forgot Password?" }).click();
  await expect(page).toHaveURL(/\/forgot-password$/);
  await expect(page.getByRole("heading", { name: "Forgot Password" })).toBeVisible();

  const emailInput = page.getByPlaceholder("you@company.com");
  await emailInput.fill(uniqueEmail);
  await expect(emailInput).toHaveValue(uniqueEmail);

  const fpPromise = page.waitForResponse(
    (res) =>
      res.url().includes("/api/v1/auth/forgot-password") &&
      res.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Send Reset Link" }).click();
  expect((await fpPromise).status()).toBe(200);
  await expect(
    page.getByText("If an account exists with this email, you will receive password reset instructions.")
  ).toBeVisible();

  // 3. Open dev reset link, test mismatch validation, then reset password
  const resetLink = await page.getByRole("link", { name: "Open Reset Password Link" }).getAttribute("href");
  await page.getByRole("link", { name: "Open Reset Password Link" }).click();
  await expect(page).toHaveURL(/\/reset-password\?token=/);

  await page.getByPlaceholder("Min 8 chars, letters & numbers").fill(newPass);
  await page.getByPlaceholder("Re-enter your new password").fill("Mismatch123");
  await page.getByRole("button", { name: "Reset Password" }).click();
  await expect(page.getByText("Passwords do not match.")).toBeVisible();

  await page.getByPlaceholder("Re-enter your new password").fill(newPass);
  const rpPromise = page.waitForResponse(
    (res) =>
      res.url().includes("/api/v1/auth/reset-password") &&
      res.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Reset Password" }).click();
  expect((await rpPromise).status()).toBe(200);
  await expect(page).toHaveURL(/\/login$/, { timeout: 5000 });

  // 4. Old password must fail (401), new password must succeed (200)
  const oldLoginPromise = page.waitForResponse(
    (res) => res.url().includes("/api/v1/auth/login") && res.request().method() === "POST"
  );
  await page.getByPlaceholder("you@company.com").fill(uniqueEmail);
  await page.getByPlaceholder("Enter your password").fill(oldPass);
  await page.getByRole("button", { name: "Sign In" }).click();
  expect((await oldLoginPromise).status()).toBe(401);

  const newLoginPromise = page.waitForResponse(
    (res) => res.url().includes("/api/v1/auth/login") && res.request().method() === "POST"
  );
  await page.getByPlaceholder("Enter your password").fill(newPass);
  await page.getByRole("button", { name: "Sign In" }).click();
  expect((await newLoginPromise).status()).toBe(200);
  await expect(page).toHaveURL(/\/$/);

  // Verify pre-reset JWT is invalidated (401) and newly issued JWT works (200)
  const postResetToken = await page.evaluate(() =>
    sessionStorage.getItem("resolveai_access_token")
  );
  const oldJwtCheck = await page.request.get(`${API_URL}/api/v1/auth/me`, {
    headers: { Authorization: `Bearer ${preResetToken}` },
  });
  expect(oldJwtCheck.status()).toBe(401);
  const newJwtCheck = await page.request.get(`${API_URL}/api/v1/auth/me`, {
    headers: { Authorization: `Bearer ${postResetToken}` },
  });
  expect(newJwtCheck.status()).toBe(200);

  // 5. Reusing the same reset link must fail (400)
  await page.goto(resetLink);
  await page.getByPlaceholder("Min 8 chars, letters & numbers").fill("AnotherPass123");
  await page.getByPlaceholder("Re-enter your new password").fill("AnotherPass123");
  const reusePromise = page.waitForResponse(
    (res) => res.url().includes("/api/v1/auth/reset-password") && res.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Reset Password" }).click();
  expect((await reusePromise).status()).toBe(400);
  await expect(page.getByText("Invalid or expired password reset token")).toBeVisible();
});
