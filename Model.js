// What to tell the user about the reader, from what systemctl show says of it.
// "" also covers a reader that ended well: it was stopped on purpose, or Linux
// reports the temperatures itself.
function problem(text) {
  var facts = {}
  String(text || "").split("\n").forEach(function(line) {
    var at = line.indexOf("=")
    if (at > 0) facts[line.slice(0, at)] = line.slice(at + 1).trim()
  })
  if (facts.LoadState === "not-found") return "missing"
  if (facts.ActiveState === "failed") return "stopped"
  return ""
}

if (typeof module !== "undefined") module.exports = { problem: problem }
