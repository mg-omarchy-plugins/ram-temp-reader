const test = require("node:test")
const assert = require("node:assert")
const Model = require("../Model.js")

test("only a missing or failed reader is worth a notification", () => {
  assert.equal(Model.problem("LoadState=not-found\nActiveState=inactive\n"), "missing")
  assert.equal(Model.problem("LoadState=loaded\nActiveState=failed\n"), "stopped")
  assert.equal(Model.problem("LoadState=loaded\nActiveState=active\n"), "")
  assert.equal(Model.problem("LoadState=loaded\nActiveState=activating\n"), "")
  assert.equal(Model.problem("LoadState=loaded\nActiveState=inactive\n"), "")
  assert.equal(Model.problem(""), "")
})
