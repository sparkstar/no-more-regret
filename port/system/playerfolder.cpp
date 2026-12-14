/* See playerfolder.h. */
#include "playerfolder.h"

#include <cctype>
#include <random>

namespace fs = std::filesystem;

namespace {

/* Whether a file's name is name, in any case (the names are ASCII). */
bool named(const fs::path &path, const std::string &name)
{
    const std::u8string have = path.filename().u8string();
    if (have.size() != name.size()) {
        return false;
    }
    for (std::size_t k = 0; k < name.size(); k++) {
        if (std::toupper(static_cast<unsigned char>(have[k])) != std::toupper(static_cast<unsigned char>(name[k]))) {
            return false;
        }
    }
    return true;
}

/* A file, or a directory and what it holds, copied, the files' times kept;
 * the first error. */
void copyTree(const fs::path &from, const fs::path &to, std::error_code &error)
{
    if (fs::is_directory(from, error)) {
        fs::create_directories(to, error);
        for (fs::directory_iterator entry(from, error); !error && entry != fs::directory_iterator();
             entry.increment(error)) {
            copyTree(entry->path(), to / entry->path().filename(), error);
        }
        return;
    }
    if (error) {
        return;
    }
    fs::copy_file(from, to, fs::copy_options::overwrite_existing, error);
    if (!error) {
        fs::last_write_time(to, fs::last_write_time(from, error), error);
    }
}

}

fs::path playerFolderOf(const PlayerFolderAsk &ask)
{
    if (!ask.asked.empty()) {
        return ask.asked;
    }
    if (!ask.windows || !ask.original || ask.script || ask.localAppData.empty()) {
        return {};
    }
    return ask.localAppData / "No More Regret" / (ask.game == "regret" ? "No Regret" : "No Remorse");
}

PlayerFolderMade makePlayerFolder(const fs::path &folder, const fs::path &gameFolder)
{
    PlayerFolderMade result;
    std::error_code error;
    if (!fs::exists(folder, error) && !error) {
        fs::path making = folder;
        making += ".new-" + std::to_string(std::random_device()());
        fs::create_directories(making, error);
        for (fs::directory_iterator entry(gameFolder, error); !error && entry != fs::directory_iterator();
             entry.increment(error)) {
            if (named(entry->path(), "savegame") || named(entry->path(), "crusader.cfg") ||
                named(entry->path(), "enhanced.cfg")) {
                copyTree(entry->path(), making / entry->path().filename(), error);
            }
        }
        if (!error) {
            fs::rename(making, folder, error);
        }
        if (error) {
            std::error_code ignored;
            fs::remove_all(making, ignored);
            result.error = error;
            return result;
        }
        result.made = true;
    }
    if (error) {
        result.error = error;
        return result;
    }
    bool saves = false;
    for (fs::directory_iterator entry(folder, error); !error && entry != fs::directory_iterator();
         entry.increment(error)) {
        saves = saves || named(entry->path(), "savegame");
    }
    if (!saves && !error) {
        fs::create_directory(folder / "SAVEGAME", error);
    }
    result.error = error;
    return result;
}
