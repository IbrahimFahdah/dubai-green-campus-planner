import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1366, height: 850 },
  });
  page.on("pageerror", (e) => console.error(e));
  page.on("console", (m) => {
    if (m.type() === "error") console.log(m.text());
  });
  await page.goto(process.env.PLANNER_URL || "http://127.0.0.1:8720");
  page.setDefaultTimeout(5000);
  await page.getByText("15,779", { exact: false }).first().waitFor();
  await page.waitForTimeout(900);
  await page.getByText("DM Block B", {exact:true}).waitFor();
  await page.getByText(/crosses 19b Street/).waitFor();
  await page.getByText(/End 0.00 m from DM Block B/).waitFor();
  const review = page.locator(".landing");
  await review.locator("summary").click();
  assert.match(await review.innerText(), /matches floor 3/);
  assert.match(await review.innerText(), /modeled solid stone frame/);
  assert.match(await review.innerText(), /139639889/);
  await review.locator("summary").click();
  console.log(await page.locator("footer").innerText());
  await page.screenshot({ path: "planner-ui/overview.png" });
  assert.match(await page.locator("footer").innerText(), /15,779/);
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const update = async (action) => {
    const response = page.waitForResponse((r) =>
      r.url().endsWith("/api/measure"),
    );
    await action();
    const r = await response;
    await page.waitForTimeout(150);
    return r.status();
  };
  const library = page.getByLabel("Design option", { exact: true });
  assert.equal(await library.inputValue(), "garden");
  assert.match(await page.locator("footer").innerText(), /16,428/);
  if (process.env.TEST_OPTION_SAVE === "1") {
    await page.mouse.click(550, 285);
    await page.getByLabel("Floors", { exact: true }).waitFor();
    await update(async () => {
      await page.getByLabel("Floors", { exact: true }).fill("4");
      await page.getByLabel("Floors", { exact: true }).press("Enter");
    });
    const edited = await page.locator("footer").innerText();
    assert.doesNotMatch(edited, /16,428/);
    await page.getByLabel("Option name").fill("Garden Court – four floors");
    await click("Save option");
    await page.getByRole("status").waitFor();
    const id = await library.inputValue();
    await page.reload();
    await page.getByText("15,779", { exact: false }).first().waitFor();
    assert.equal(await library.inputValue(), id);
    assert.equal(await page.locator("footer").innerText(), edited);
    await update(() => library.selectOption("garden"));
    assert.match(await page.locator("footer").innerText(), /16,428/);
    await update(() => library.selectOption(id));
    assert.equal(await page.locator("footer").innerText(), edited);
    await update(() => library.selectOption("garden"));
    console.log("Saved and reopened option, preserved starter");
    await page.waitForTimeout(700);
  }
  await page.mouse.click(234, 336);
  await page
    .getByText(/23978061/)
    .first()
    .waitFor();
  assert.equal(await page.getByLabel("Study area").count(), 0);
  await page.getByText("East of HQ", { exact: true }).waitFor();
  await click("3D");
  await page.getByText(/7 storeys/).waitFor();
  await page.waitForTimeout(1100);
  await page.screenshot({ path: "planner-ui/hq-3d.png" });
  await click("Nearby heights");
  assert.equal(
    await page
      .getByRole("button", { name: "Nearby heights" })
      .getAttribute("aria-pressed"),
    "true",
  );
  await click("Nearby heights");
  await click("2D");
  await page.waitForTimeout(700);
  await update(() => library.selectOption("blank"));
  assert.equal(await review.count(), 0);
  await click("Building");
  // Temporary interaction in a mapped parking row. Never stored or loaded as context.
  for (const [x, y] of [
    [570, 307],
    [706, 330],
    [685, 364],
    [550, 343],
  ])
    await page.mouse.click(x, y);
  assert.equal(await update(() => click("Finish")), 200);
  const input = async (label, value) =>
    update(async () => {
      const el = page.getByLabel(label, { exact: true });
      await el.fill(value);
      await el.press("Enter");
    });
  const before = await page.locator("footer").innerText();
  assert.equal(await input("Floors", "5"), 200);
  const decks = page.getByRole("combobox", { name: "Parking levels" });
  await decks.waitFor();
  assert.equal(await update(() => decks.selectOption("2")), 200);
  assert.equal(await input("Spaces per deck", "20"), 200);
  assert.equal(await input("Floors", "1"), 422);
  assert.equal(await decks.inputValue(), "2");
  const after = await page.locator("footer").innerText();
  assert.notEqual(before, after);
  assert.equal(await input("East Δ (m)", "300"), 422);
  assert.equal(await page.locator("footer").innerText(), after);
  await click("3D");
  await page.waitForTimeout(950);
  assert.equal(await page.locator(".toolbar .on").innerText(), "3D");
  await click("2D");
  await update(() => click("Remove"));
  await update(() => page.getByLabel("Basements").selectOption("2"));
  await input("Surface spaces", "0");
  await input("Per basement", "35");
  assert.match(await page.locator("aside").innerText(), /supply 70/);
  assert.match(await page.locator("footer").innerText(), /15,779/);
  console.log("Passed browser interactions");
  page.on("dialog", (dialog) => dialog.accept());
  await update(() => library.selectOption("garden"));
  const original = await page.locator("footer").innerText();
  const [download] = await Promise.all([
    page.waitForEvent("download", { timeout: 20000 }),
    click("Export to Visualizer"),
  ]);
  assert.match(download.suggestedFilename(), /\.zip$/);
  await update(() => library.selectOption("blank"));
  const zip = page.getByLabel("Planner ZIP");
  await zip.setInputFiles(await download.path());
  await page.getByText(/Imported Garden Court/).waitFor({ timeout: 20000 });
  await page.getByRole("button", { name: /Civic services · P1/ }).click();
  assert.equal(await decks.inputValue(), "1");
  assert.equal(await page.locator("footer").innerText(), original);
  await zip.setInputFiles({
    name: "broken.zip",
    mimeType: "application/zip",
    buffer: Buffer.from("bad"),
  });
  await page.getByRole("alert").waitFor();
  assert.equal(await page.locator("footer").innerText(), original);
  console.log("Verified ZIP round trip and rejected invalid ZIP");
  await click("3D");
  await click("View Block B");
  await page.locator(".detail-view").waitFor();
  await page.waitForTimeout(1400);
  await page.screenshot({path:"planner-ui/block-b.png"});
  await review.locator("summary").click();
  await review.evaluate(el => el.scrollIntoView({block:"start"}));
  await page.screenshot({path:"output/p5/landing.png"});
} finally {
  await browser.close();
}
