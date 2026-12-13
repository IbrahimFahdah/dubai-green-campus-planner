import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 940 },
  });
  const errors = [];
  page.on("pageerror", (e) => {
    errors.push(e);
    console.error(e);
  });
  page.on("console", (m) => {
    if (m.type() === "error") console.log(m.text());
  });
  await page.goto(process.env.PLANNER_URL || "http://127.0.0.1:8725");
  const button = (name) =>
    page.locator("section").getByRole("button", { name, exact: true }).click();
  async function shot(name) {
    await page.waitForTimeout(850);
    await page.screenshot({ path: "output/p5/" + name + ".png" });
  }
  await page
    .getByText(/15,779/)
    .first()
    .waitFor();
  await button("Explore 3D");
  await page.locator(".studio canvas").waitFor();
  await page.getByText(/47 ground bays drawn/).waitFor();
  await shot("Campus");
  for (const view of ["Bridge", "Inside", "Walk", "Parking"]) {
    await button(view);
    if (view === "Walk") await page.keyboard.press("w");
    await shot(view);
  }
  await page.getByLabel("Show through floor").selectOption("1");
  await page
    .locator(".switches")
    .getByLabel("Landscape", { exact: true })
    .uncheck();
  await page
    .locator(".switches")
    .getByLabel("Landscape", { exact: true })
    .check();
  await button("Campus");
  await shot("Floor");
  await button("2D");
  await page.getByLabel("Shadows").check();
  await shot("Shade");
  const old = await page.locator(".readings").innerText();
  const update = async (action) => {
    const wait = page.waitForResponse((r) => r.url().endsWith("/api/measure"));
    await action();
    assert.equal((await wait).status(), 200);
    await page.waitForTimeout(550);
  };
  await update(() => page.getByLabel("Typical date").fill("2025-12-21"));
  assert.notEqual(await page.locator(".readings").innerText(), old);
  await shot("Winter");
  await update(() => page.getByLabel("Dubai time").selectOption("0"));
  assert.match(await page.locator(".readings").innerText(), /—/);
  assert.deepEqual(errors, []);
  console.log(
    "Passed studio, navigation, cutaway, season, shade and night checks",
  );
} finally {
  await browser.close();
}
