class_name SimBridge
extends RefCounted
## Client of simulation/tools/godot_bridge.js: the authoritative MatchEngine runs in a Node 22 process,
## Godot sends one JSON line per request and reads one JSON line back. Godot itself settles nothing.
## Node is found as ALPENFRONT_NODE, else `node` on PATH.

const BRIDGE := "res://simulation/tools/godot_bridge.js"

var stdio: FileAccess
var stderr: FileAccess
var pid := -1
var next_id := 1
var last_error := ""


func open() -> bool:
	var node := OS.get_environment("ALPENFRONT_NODE")
	if node.is_empty():
		node = "node.exe" if OS.get_name() == "Windows" else "node"
	var script := ProjectSettings.globalize_path(BRIDGE)
	var process := OS.execute_with_pipe(node, [script])
	if process.is_empty():
		last_error = "Nie udało się uruchomić Node (%s). Zainstaluj Node 22 albo ustaw ALPENFRONT_NODE." % node
		return false
	stdio = process.stdio
	stderr = process.stderr
	pid = process.pid
	var hello := request({"cmd": "hello"})
	if not hello.get("ok", false):
		close()
		return false
	if int(hello.get("protocol", 0)) != 1:
		last_error = "Nieznana wersja pomostu: %s" % hello.get("protocol")
		close()
		return false
	return true


## Sends one request and waits for its reply. A failed reply carries "ok": false and "error".
func request(payload: Dictionary) -> Dictionary:
	if stdio == null:
		return {"ok": false, "error": last_error if not last_error.is_empty() else "Pomost nie działa"}
	var message := payload.duplicate()
	message.id = next_id
	next_id += 1
	stdio.store_line(JSON.stringify(message))
	stdio.flush()
	var line := stdio.get_line()
	if line.is_empty():
		last_error = "Pomost zakończył pracę. " + (stderr.get_as_text() if stderr != null else "")
		stdio = null
		return {"ok": false, "error": last_error}
	var reply: Variant = JSON.parse_string(line)
	if not reply is Dictionary:
		last_error = "Niepoprawna odpowiedź pomostu"
		return {"ok": false, "error": last_error}
	if not reply.get("ok", false):
		last_error = str(reply.get("error", "błąd"))
	return reply


func close() -> void:
	if stdio != null:
		stdio.store_line(JSON.stringify({"id": next_id, "cmd": "quit"}))
		stdio.flush()
		stdio.get_line()
		stdio = null
	if pid > 0 and OS.is_process_running(pid):
		OS.kill(pid)
	pid = -1
