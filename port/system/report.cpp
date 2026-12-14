/* See report.h. */
#include "report.h"
#include "gamefolder.h"
#include "gamememory.h"
#include "host.h"
#include "hostpath.h"
#include "window.h"
#include "crash.h"
#include "profile.h"

#include <atomic>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <string>

namespace {

/* text without its carriage returns and the spaces and line ends at its
 * ends: the game's messages end their lines as DOS does and often start
 * with one. */
std::string trimmedText(const char *text)
{
    std::string kept;
    for (const char *at = text; *at != 0; at++) {
        if (*at != '\r') {
            kept += *at;
        }
    }
    const std::size_t first = kept.find_first_not_of(" \n\t");
    if (first == std::string::npos) {
        return "";
    }
    return kept.substr(first, kept.find_last_not_of(" \n\t") - first + 1);
}

/* The text at the end of regret.log, after the time, its lines one; in the
 * player's folder with one (gamefolder.h). */
void logLine(const char *text)
{
    const std::filesystem::path name = std::string(PROFILE_NAME) + ".log";
    if (std::FILE *log = portHostFopen(playerFolder().empty() ? name : playerFolder() / name, "a")) {
        char when[32];
        const std::time_t now = std::time(nullptr);
        std::strftime(when, sizeof(when), "%Y-%m-%d %H:%M:%S", std::localtime(&now));
        std::string line = trimmedText(text);
        for (char &c : line) {
            c = c == '\n' ? ' ' : c;
        }
        std::fprintf(log, "%s %s\n", when, line.c_str());
        std::fclose(log);
    }
}

}

std::string endMessageText(const char *reason, const char *reportPath)
{
    std::string text = "The game stopped because of an error.";
    if (const std::string why = trimmedText(reason != nullptr ? reason : ""); !why.empty()) {
        text += "\n\n";
        text += why;
    }
    if (reportPath != nullptr && *reportPath != 0) {
        text += "\n\nA report of it is in\n";
        text += reportPath;
    }
    return text;
}

void hostEndMessage(const char *text)
{
    const SystemSide systemSide;
    /* Once, from either of the run's threads (window.h): the game thread's
     * halt, the window thread's failure. */
    static std::atomic<bool> said{false};

    if (!windowRun() || said.exchange(true)) {
        return;
    }
    logLine(text);
    windowMessage(endMessageText(text, crashReportPath()).c_str());
}

void hostNotice(const char *text)
{
    const SystemSide systemSide;
    char line[512];
    std::snprintf(line, sizeof(line), "%s: %s", PROFILE_NAME, text);
    std::fflush(stdout);
    std::fprintf(stderr, "%s\n", line);
    std::fflush(stderr);
    if (windowRun()) {
        logLine(line);
    }
}

void portRefuse(const char *format, ...)
{
    char text[512];
    std::snprintf(text, sizeof(text), "%s: ", PROFILE_NAME);
    const std::size_t prefix = std::strlen(text);
    std::va_list arguments;
    va_start(arguments, format);
    std::vsnprintf(text + prefix, sizeof(text) - prefix, format, arguments);
    va_end(arguments);
    std::fflush(stdout);
    std::fprintf(stderr, "%s\n", text);
    std::fflush(stderr);
    windowExit(3);
}

void portCannotStart(const char *format, ...)
{
    char text[2048];
    std::va_list arguments;
    va_start(arguments, format);
    std::vsnprintf(text, sizeof(text), format, arguments);
    va_end(arguments);
    std::fflush(stdout);
    std::fprintf(stderr, "%s: %s\n", PROFILE_NAME, text);
    std::fflush(stderr);
    if (windowRun()) {
        windowMessage(text);
    }
    windowExit(3);
}

void portEnd(int code, const char *format, ...)
{
    char text[512];
    std::snprintf(text, sizeof(text), "%s: ", PROFILE_NAME);
    const std::size_t prefix = std::strlen(text);
    std::va_list arguments;
    va_start(arguments, format);
    std::vsnprintf(text + prefix, sizeof(text) - prefix, format, arguments);
    va_end(arguments);
    std::fflush(stdout);
    std::fprintf(stderr, "%s\n", text);
    std::fflush(stderr);
    crashReport(text);
    hostEndMessage(text);
    windowExit(code);
}
