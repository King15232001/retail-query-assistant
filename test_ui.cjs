const fs = require("fs"),
  vm = require("vm"),
  assert = require("assert");
const nodes = {},
  el = (id) => (nodes[id] ??= { value: "", querySelector: () => ({}) });
const c = {
  document: { getElementById: el, querySelector: el, querySelectorAll: () => [{}, {}] },
  location: { protocol: "file:" },
};
const code = fs.readFileSync("index.html", "utf8").split("<script>")[1].split("</script>")[0];
const run = (s) => vm.runInNewContext(code + ";" + s, { ...c });

let a = run("examples.map(q=>local(parse(q)))");
console.log(a.map((x) => x.rows[0]));
fs.writeFileSync("examples.json", JSON.stringify(a, null, 2));
if (process.argv[2])
  (async () => {
    for (let r of a) {
      let o = await (
        await fetch("http://127.0.0.1:8765/analyse", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ plan: r.plan }),
        })
      ).json();
      assert.deepStrictEqual(JSON.stringify(r.rows), JSON.stringify(o.rows));
    }
    console.log("SQL parity OK");
  })();
