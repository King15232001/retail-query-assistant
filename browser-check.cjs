const { chromium } = require("playwright"),
  assert = require("node:assert/strict"),
  { pathToFileURL } = require("node:url"),
  fs = require("node:fs");
async function check() {
  const b = await chromium.launch({ channel: "chrome" });
  try {
    const p = await b.newPage({ viewport: { width: 1320, height: 910 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.setDefaultTimeout(10000);
    const click = (name) => p.getByRole("button", { name, exact: true }).click();
    const shot = async () => {
      if (!process.argv[2]) await p.evaluate(() => document.fonts.ready);
      if (!process.argv[2]) await p.screenshot({ path: "preview.png", fullPage: true });
    };
    p.on("pageerror", (e) => console.warn(e.message));
    await p.goto(process.argv[2] || pathToFileURL(process.cwd() + "/index.html").href);
    await p.waitForSelector("#answer h2");
    for (let i = 0; i < 5; i++) {
      await p.locator(".examples button").nth(i).click();
      assert.match(
        await p.innerText("#answer h2"),
        new RegExp(["Store", "Laptop bag", "Bags", "Bengaluru", "Ink refill"][i]),
      );
      if (i === 1) await shot();
      if (i === 1) {
        await click("Table");
        assert.equal(await p.locator("#table tbody tr").count(), 5);
        await click("Chart");
        assert(await p.isVisible("#bars"));
        await click("Data dictionary");
        await click("Close");
      }
    }
    await p.fill("#q", "Revenue by city in 2027");
    await click("Analyse →");
    assert.match(await p.innerText("#answer"), /full year/);
    await p.setViewportSize({ width: 390, height: 844 });
    assert(await p.evaluate(() => document.documentElement.scrollWidth <= 390));
    assert.deepEqual(errors, []);
    console.log("PASS", await p.title());
  } finally {
    await b.close();
  }
}
check().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
