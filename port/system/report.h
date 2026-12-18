/* How a run says why it ends. The game's halts (halt.cpp) print on the
 * standard output and the port's own ends on the standard error in any run,
 * and the crash report (compat/crash.h) has why, with the code's place; a
 * run with a window has no console to see them (a Windows program's closes
 * with it, one started from the desktop has none), so the why goes to the
 * end of regret.log in the player's folder (gamefolder.h), else the current
 * directory (the install's), with the time, and a message box over the
 * window says that the game stopped, why (without the code's place, which
 * is for the report: a file that cannot be opened, with its place on the
 * host and the host's reason) and where the report is (endMessageText).
 * Script runs (the tests) and the build without a window leave the box and
 * the log out. hostEndMessage (host.h) is the game's way in; hostNotice
 * puts what a run passes over and goes on from on the standard error and,
 * with a window, in regret.log. A mistake in what the run was given (the
 * command line, a recording, a script, a tool's variable) is no crash:
 * portRefuse says it on the standard error alone; a folder the run cannot
 * write to, portCannotStart, in a message box too. */
#ifndef PORT_REPORT_H
#define PORT_REPORT_H
#include <string>

/* The port's own end: "regret: " and the text on the standard error, after
 * what the standard output holds; the crash report and hostEndMessage with
 * it; then the exit code. */
[[noreturn, gnu::format(printf, 2, 3)]] void portEnd(int code, const char *format, ...);
/* The end of a run given something it cannot take: "regret: " and the text
 * on the standard error, then the exit code 3; no crash report, box or
 * log. */
[[noreturn, gnu::format(printf, 1, 2)]] void portRefuse(const char *format, ...);
/* The end of a run that cannot start where it is (a folder it cannot
 * write to: gamefolder.h's checkWritableFolder): "regret: " and the text on
 * the standard error, the text in a message box in a run with a window,
 * then the exit code 3; no crash report or log. */
[[noreturn, gnu::format(printf, 1, 2)]] void portCannotStart(const char *format, ...);
/* The message box's text at the end: the game stopped, why (reason, the
 * game's DOS line ends and the spaces at its ends left out; nothing when it
 * is empty), and the report's place when there is one (nullptr: none). */
[[nodiscard]] std::string endMessageText(const char *reason, const char *reportPath);
#endif
