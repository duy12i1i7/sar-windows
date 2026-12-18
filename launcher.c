#include <windows.h>
int WINAPI WinMain(HINSTANCE self, HINSTANCE prev, LPSTR args, int show) {
    wchar_t dir[MAX_PATH], cmd[]=L"runtime\\pythonw.exe runtime\\app.py";
    DWORD n=GetModuleFileNameW(NULL,dir,MAX_PATH);
    while(n && dir[n-1]!=L'\\') --n;
    dir[n]=0;
    STARTUPINFOW si={sizeof(si)};
    PROCESS_INFORMATION pi={0};
    if(!n || !SetCurrentDirectoryW(dir) ||
       !CreateProcessW(L"runtime\\pythonw.exe",cmd,NULL,NULL,FALSE,0,NULL,NULL,&si,&pi)) {
        MessageBoxW(NULL,L"Extract the entire ZIP to a short path, e.g. C:\\SAR, then try again.",L"SAR",MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
