import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons as Commons
import "Model.js" as Model

// Watches the system service that does the reading, which a plugin has no
// rights for, and says so once when it is not installed or has stopped.
Item {
  id: root

  property string told: ""

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  readonly property string setup: decodeURIComponent(String(Qt.resolvedUrl("setup")).replace(/^file:\/\//, ""))

  function judge(text) {
    var problem = Model.problem(text)
    if (problem !== "" && problem !== told) {
      Quickshell.execDetached(["omarchy-notification-send", "-g", "\u{F035B}",
        strings.t(problem + ".title"), strings.t(problem + ".text"),
        // This one takes a line of shell, where the path has to be quoted.
        "--exec", "omarchy-launch-floating-terminal-with-presentation", "'" + setup.replace(/'/g, "'\\''") + "' install"])
    }
    told = problem
  }

  Timer {
    // The first look waits for the desktop to settle, and for the service's own tries.
    property bool first: true
    interval: first ? 20000 : 60000
    running: true
    repeat: true
    onTriggered: {
      first = false
      if (!check.running) check.running = true
    }
  }

  Process {
    id: check
    command: ["systemctl", "show", "-p", "LoadState,ActiveState", "mg-ram-temp-reader.service"]
    stdout: StdioCollector { onStreamFinished: root.judge(text) }
  }
}
