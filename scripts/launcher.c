/* Portable Windows bootstrap. The application and all its rules are Python. */
#include <windows.h>
#include <strsafe.h>

#define PATH_CAPACITY 32768

static wchar_t directory[PATH_CAPACITY];
static wchar_t application[PATH_CAPACITY];
static wchar_t interpreter[PATH_CAPACITY];
static wchar_t library[PATH_CAPACITY];
static wchar_t command[PATH_CAPACITY];

static int show_error(const wchar_t *message) {
    MessageBoxW(NULL, message, L"Last Chamber", MB_OK | MB_ICONERROR);
    return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR arguments, int show) {
    (void)instance;
    (void)previous;
    (void)arguments;
    (void)show;
    DWORD length = GetModuleFileNameW(NULL, directory, PATH_CAPACITY);
    if (!length || length == PATH_CAPACITY) {
        return show_error(L"Could not locate the game files.");
    }
    wchar_t *separator = wcsrchr(directory, L'\\');
    if (separator == NULL) {
        return show_error(L"Could not locate the game directory.");
    }
    *separator = L'\0';

    if (FAILED(StringCchPrintfW(application, PATH_CAPACITY, L"%ls\\app", directory)) ||
        FAILED(StringCchPrintfW(interpreter, PATH_CAPACITY, L"%ls\\runtime\\bin\\pythonw.exe", directory)) ||
        FAILED(StringCchPrintfW(command, PATH_CAPACITY, L"\"%ls\" -s -B \"%ls\\main.py\"", interpreter, application))) {
        return show_error(L"The game folder path is too long.");
    }
    SetEnvironmentVariableW(L"PYTHONPATH", NULL);
    SetEnvironmentVariableW(L"PYTHONPLATLIBDIR", NULL);
    if (FAILED(StringCchPrintfW(library, PATH_CAPACITY, L"%ls\\runtime", directory)) ||
        !SetEnvironmentVariableW(L"PYTHONHOME", library) ||
        FAILED(StringCchPrintfW(library, PATH_CAPACITY, L"%ls\\runtime\\lib\\tcl8.6", directory)) ||
        !SetEnvironmentVariableW(L"TCL_LIBRARY", library) ||
        FAILED(StringCchPrintfW(library, PATH_CAPACITY, L"%ls\\runtime\\lib\\tk8.6", directory)) ||
        !SetEnvironmentVariableW(L"TK_LIBRARY", library)) {
        return show_error(L"Could not initialize the bundled Python and Tcl/Tk runtime.");
    }

    STARTUPINFOW startup = {0};
    PROCESS_INFORMATION process = {0};
    startup.cb = sizeof(startup);
    if (!CreateProcessW(interpreter, command, NULL, NULL, FALSE, 0, NULL, application, &startup, &process)) {
        return show_error(L"The bundled runtime could not start. Extract the entire LastChamber folder before opening the game.");
    }
    CloseHandle(process.hThread);
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD result = 1;
    GetExitCodeProcess(process.hProcess, &result);
    CloseHandle(process.hProcess);
    if (result != 0) {
        return show_error(L"The application exited with an error. Check that the bundled files are intact.");
    }
    return 0;
}
