/* The player's folder: where a run keeps the player's files (the saves in
 * SAVEGAME, crusader.cfg, enhanced.cfg) and the files the game makes, when
 * not in the game's folder. On Windows a store's install of the game is
 * under Program Files, which a program run without the administrator's
 * rights cannot write to; there the port keeps them in the user's
 * %LOCALAPPDATA%\No More Regret\<the game>, as each run, with the rights or
 * without, finds them: whenever the program runs in a folder with the
 * original's program (gamefolder.h), not for a script's run (a test's,
 * REGRET_SCRIPT), which keeps to the folder it was given. REGRET_PLAYER_FOLDER
 * names one on any host (a test's, or one of a player's on Windows for
 * each copy of the game). The first run fills it with the game folder's
 * player's files; after that they are only there (hostpath.h's
 * portPlayerFolder), and the game folder's files are read where they are.
 * gamefolder.cpp chooses it as the run starts. */
#ifndef PORT_PLAYERFOLDER_H
#define PORT_PLAYERFOLDER_H
#include <filesystem>
#include <string>
#include <system_error>

/* What the choice of the player's folder takes. */
struct PlayerFolderAsk {
    /* The host is Windows. */
    bool windows = false;
    /* The game's folder holds the original's program (an install of the
     * player's, not one of the tools'): gamefolder.h's GameFolder::program. */
    bool original = false;
    /* The run follows REGRET_SCRIPT's script. */
    bool script = false;
    /* REGRET_PLAYER_FOLDER's, empty without it. */
    std::filesystem::path asked;
    /* Windows' %LOCALAPPDATA%, empty without it. */
    std::filesystem::path localAppData;
    /* The game: "regret" or "remorse" (gamefolder.h's Original::game). */
    std::string game;
};
/* The player's folder of a run, empty for none (the game's folder): the
 * one asked for, else on Windows for a game folder with the original's
 * program and no script, %LOCALAPPDATA%\No More Regret\No Regret (or No
 * Remorse). */
[[nodiscard]] std::filesystem::path playerFolderOf(const PlayerFolderAsk &ask);

/* What making the player's folder did. */
struct PlayerFolderMade {
    /* Made now (and filled), not there before. */
    bool made = false;
    /* The first error, none when the folder is there with its SAVEGAME. */
    std::error_code error;
};
/* The player's folder made when it is not there, with the game folder's
 * player's files (savegame\ and what it holds, crusader.cfg, enhanced.cfg,
 * in any case), their times kept, and SAVEGAME when the game folder has
 * none; made beside it under another name and renamed, so that a copy that
 * failed half way is not taken for one made. A folder that is there is
 * left as it is, but for a SAVEGAME it lacks. */
PlayerFolderMade makePlayerFolder(const std::filesystem::path &folder, const std::filesystem::path &gameFolder);
#endif
