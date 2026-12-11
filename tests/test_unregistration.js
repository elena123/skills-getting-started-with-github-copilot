const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
  constructor(tag = "") {
    this.tag = tag;
    this.children = [];
    this.events = {};
    this.attributes = {};
    this.value = "";
    this.classList = { add() {}, remove() {} };
  }

  appendChild(child) { this.children.push(child); }
  addEventListener(event, callback) { this.events[event] = callback; }
  setAttribute(name, value) { this.attributes[name] = value; }
  set innerHTML(value) { this.html = value; this.children = []; }
  set length(value) { this.children.length = value; }
}

async function setup(deleteResponse) {
  const elements = Object.fromEntries(
    ["activities-list", "activity", "signup-form", "message", "email"].map(
      (id) => [id, new Element()]
    )
  );
  elements.activity.appendChild(new Element("option"));
  let ready;
  const document = {
    addEventListener(event, callback) { if (event === "DOMContentLoaded") ready = callback; },
    getElementById(id) { return elements[id]; },
    createElement(tag) { return new Element(tag); },
  };
  const activities = {
    "Art & Chess": {
      description: "Activities",
      schedule: "Monday",
      max_participants: 5,
      participants: ["first+test@example.com"],
    },
  };
  const requests = [];
  const fetch = async (url, options) => {
    requests.push({ url, options });
    if (options?.method === "DELETE") {
      if (deleteResponse.ok) activities["Art & Chess"].participants = [];
      return deleteResponse;
    }
    return { ok: true, json: async () => activities };
  };
  const source = fs.readFileSync(path.join(__dirname, "../src/static/app.js"), "utf8");
  vm.runInNewContext(source, {
    document,
    fetch,
    console: { error() {} },
    setTimeout() {},
  });
  ready();
  await new Promise((resolve) => setImmediate(resolve));
  elements.activity.value = "Art & Chess";
  const participants = () => elements["activities-list"].children[0].children[0];
  return { elements, participants, requests };
}

test("delete button unregisters and refreshes the card without clearing the selection", async () => {
  const { elements, participants, requests } = await setup({ ok: true });
  const button = participants().children[1].children[0].children[1];
  assert.equal(button.type, "button");
  assert.equal(button.attributes["aria-label"], "Unregister first+test@example.com from Art & Chess");

  await button.events.click();

  assert.equal(
    requests[1].url,
    "/activities/Art%20%26%20Chess/signup?email=first%2Btest%40example.com"
  );
  assert.equal(requests[1].options.method, "DELETE");
  assert.equal(participants().children[0].textContent, "Participants (0)");
  assert.equal(participants().children[1].textContent, "No participants yet.");
  assert.equal(elements.activity.value, "Art & Chess");
  assert.equal(elements.activity.children.length, 2);
});

test("failed deletion leaves the participant visible and shows an error", async () => {
  const { participants } = await setup({
    ok: false,
    json: async () => ({ detail: "Student not signed up for this activity" }),
  });
  const section = participants();
  const button = section.children[1].children[0].children[1];

  await button.events.click();

  assert.equal(section.children[0].textContent, "Participants (1)");
  assert.equal(section.children[2].textContent, "Student not signed up for this activity");
  assert.equal(button.disabled, false);
});
