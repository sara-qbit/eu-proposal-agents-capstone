import { expect, test, type Page } from "@playwright/test";

// v2.3 visible errors: a failed save or agent call shows its typed message, keeps the
// user's edit and offers a Retry. Backend failures are injected with page.route.
const api = "http://localhost:8000/api";

async function newWorkspace(request: import("@playwright/test").APIRequestContext) {
  return (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
}

/** Fails every matching request with the given status and typed error body while `on()` is true. */
async function failWhile(page: Page, url: string | RegExp, method: string, on: () => boolean, status: number, body: object) {  // prettier-ignore
  await page.route(url, (route) => {
    if (route.request().method() === method && on()) {
      return route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    }
    return route.fallback();
  });
}

test("a failed autosave is shown, keeps the edit and Retry saves it", async ({ page, request }) => {
  const ws = await newWorkspace(request);
  let failing = true;
  await failWhile(page, new RegExp(`/api/workspaces/${ws.id}$`), "PATCH", () => failing, 502, {
    error: "external_api_error",
    message: "The database did not answer.",
  });

  await page.goto(`/planning?ws=${ws.id}`);
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  const pubs = page.getByPlaceholder(/Deep learning for short-term load forecasting/);
  await pubs.fill("Grid paper, 2025");

  const alert = page.getByRole("alert").filter({ hasText: "Your changes are not saved yet" });
  await expect(alert).toBeVisible();
  await expect(alert).toContainText("The database did not answer.");
  await expect(pubs).toHaveValue("Grid paper, 2025");

  // the unsaved edit survives a reload and is saved again from this browser
  await page.reload();
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  await expect(pubs).toHaveValue("Grid paper, 2025");
  await expect(alert).toBeVisible();

  failing = false;
  await alert.getByRole("button", { name: "Retry" }).click();
  await expect(alert).toHaveCount(0);
  await expect
    .poll(async () => (await (await request.get(`${api}/workspaces/${ws.id}`)).json()).pubs)
    .toBe("Grid paper, 2025");
});

test("a failed agent call shows its typed message and Retry runs it again", async ({ page, request }) => {
  const ws = await newWorkspace(request);
  let calls = 0;
  await page.route(new RegExp(`/api/workspaces/${ws.id}/actions/ideas$`), (route) => {
    calls += 1;
    if (calls === 1) {
      return route.fulfill({
        status: 502,
        contentType: "application/json",
        body: JSON.stringify({ error: "llm_output_error", message: "The agent's answer was incomplete, please try again." }),  // prettier-ignore
      });
    }
    const idea = { title: "Retried idea", summary: "s", builds_on: "", beyond: "", excellence: "", publications: [], citations: [] };  // prettier-ignore
    const result = { type: "result", action: "ideas", agent_data: { ideas: [idea] }, usage: { input_tokens: 0, output_tokens: 0, cost_usd: 0 } };  // prettier-ignore
    return route.fulfill({ status: 200, contentType: "text/event-stream", body: `data: ${JSON.stringify(result)}\n\n` });  // prettier-ignore
  });

  await page.goto(`/planning?ws=${ws.id}`);
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  await page.getByRole("button", { name: /Generate ideas/ }).click();

  const alert = page.getByRole("alert").filter({ hasText: "The agent's answer was incomplete" });
  await expect(alert).toBeVisible();
  await expect(alert).toContainText("choose another model");
  await alert.getByRole("button", { name: "Retry" }).click();

  await expect(page.getByText("Retried idea")).toBeVisible();
  await expect(alert).toHaveCount(0);
  expect(calls).toBe(2);
});

test("a refused agent-data edit says to change the data instead of retrying", async ({ page, request }) => {
  const ws = await newWorkspace(request);
  await request.patch(`${api}/workspaces/${ws.id}/agent-data`, {
    data: { ideas: [{ title: "Idea to discuss", summary: "s", builds_on: "", beyond: "", excellence: "", publications: [], citations: [] }] },  // prettier-ignore
  });
  let refusing = true;
  await failWhile(page, new RegExp(`/api/workspaces/${ws.id}/agent-data$`), "PATCH", () => refusing, 422, {
    error: "user_input_error",
    message: "The chosen idea does not exist.",
    field: "focus_idea",
  });

  await page.goto(`/planning?ws=${ws.id}`);
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  await page.getByRole("button", { name: /Discuss this idea/ }).click();

  const alert = page.getByRole("alert").filter({ hasText: "The chosen idea does not exist." });
  await expect(alert).toBeVisible();
  await expect(alert).toContainText("Change it");
  await expect(alert.getByRole("button", { name: "Retry" })).toHaveCount(0);

  // the next accepted edit clears the error
  refusing = false;
  await page.getByRole("button", { name: /Discuss this idea/ }).click();
  await expect(alert).toHaveCount(0);
  await expect
    .poll(async () => (await (await request.get(`${api}/workspaces/${ws.id}/agent-data`)).json()).focus_idea)  // prettier-ignore
    .toBe(0);
});

test("a refused edit is set aside and does not block other edits", async ({ page, request }) => {
  const ws = await newWorkspace(request);
  // the backend refuses every patch that contains the publications (it saves nothing of it)
  await page.route(new RegExp(`/api/workspaces/${ws.id}$`), (route) => {
    const body = route.request().postData() || "";
    if (route.request().method() === "PATCH" && body.includes('"pubs"')) {
      return route.fulfill({ status: 422, contentType: "application/json", body: JSON.stringify({ error: "user_input_error", message: "Publications are too long.", field: "pubs" }) });  // prettier-ignore
    }
    return route.fallback();
  });

  await page.goto(`/planning?ws=${ws.id}`);
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  await page.getByPlaceholder(/Deep learning for short-term load forecasting/).fill("Too long");
  const alert = page.getByRole("alert").filter({ hasText: "Publications are too long." });
  await expect(alert).toBeVisible();

  await page.getByPlaceholder(/machine learning, smart grids/).fill("smart grids");
  await expect
    .poll(async () => (await (await request.get(`${api}/workspaces/${ws.id}`)).json()).search.extra)
    .toBe("smart grids");
  await expect(alert).toBeVisible(); // the refused publications still need a change
});
