; Premnath ERP - Windows installer (native Flutter app).
; Built by windows/installer/build_installer.ps1; do not run makensis by hand
; unless you pass /DAPP_VERSION=x.y.z and /DSOURCE_DIR=<Release folder>.
;
; * Per person, no admin: %LOCALAPPDATA%\Programs\Premnath ERP.
; * Start menu + desktop shortcut, entry in Settings > Apps (uninstall).
; * Silent: "/S". The app's own updater runs "/S --force-run" (install, then
;   open the app again). The old Electron updater (desktop/ 1.1) also runs
;   "/S --updated --force-run", so publishing this installer on the portal's
;   Windows app page moves those PCs to the native app by themselves.
; * Removes the old Electron "Premnathrail Portal" app (same portal, replaced
;   by this app) - silently, only if it is installed for this person.

Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

!ifndef APP_VERSION
  !error "Pass /DAPP_VERSION=x.y.z"
!endif
!ifndef SOURCE_DIR
  !error "Pass /DSOURCE_DIR=<flutter Release folder>"
!endif
!ifndef APP_ICON
  !error "Pass /DAPP_ICON=<app_icon.ico>"
!endif
!ifndef OUT_FILE
  !define OUT_FILE "PremnathERP-Setup-${APP_VERSION}.exe"
!endif

!define APP_NAME "Premnath ERP"
!define APP_EXE "premnath_erp.exe"
!define COMPANY "Premnath Rail Tools"
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\PremnathERP"
!define RUN_KEY "Software\Microsoft\Windows\CurrentVersion\Run"

Name "${APP_NAME}"
OutFile "${OUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\${APP_NAME}"
InstallDirRegKey HKCU "${UNINST_KEY}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "${COMPANY}"

VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "CompanyName" "${COMPANY}"
VIAddVersionKey "FileDescription" "${APP_NAME} Setup"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "LegalCopyright" "${COMPANY}"

!define MUI_ICON "${APP_ICON}"
!define MUI_UNICON "${APP_ICON}"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Open ${APP_NAME} now"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Close a running copy so its files can be replaced.
!macro CloseApp
  nsExec::Exec 'taskkill /F /IM "${APP_EXE}"'
  Pop $0
  Sleep 800
!macroend

; The old Electron app (desktop/, "Premnathrail Portal"): run its own silent
; uninstaller. electron-builder registers it per person under a GUID key.
Function RemoveElectronApp
  StrCpy $1 0
  loop:
    EnumRegKey $2 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall" $1
    StrCmp $2 "" done
    ReadRegStr $3 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\$2" "DisplayName"
    ${If} $3 == "Premnathrail Portal"
      ReadRegStr $4 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\$2" "QuietUninstallString"
      ${If} $4 == ""
        ReadRegStr $4 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\$2" "UninstallString"
        StrCpy $4 '$4 /S'
      ${EndIf}
      DetailPrint "Removing the old Premnathrail Portal app..."
      nsExec::Exec 'taskkill /F /IM "Premnathrail Portal.exe"'
      Pop $0
      ExecWait '$4' $0
      Goto done
    ${EndIf}
    IntOp $1 $1 + 1
    Goto loop
  done:
FunctionEnd

Section "Install"
  !insertmacro CloseApp
  SetOutPath "$INSTDIR"
  ; Fresh copy: no files left over from an older version.
  RMDir /r "$INSTDIR\data"
  File /r "${SOURCE_DIR}\*.*"
  WriteUninstaller "$INSTDIR\Uninstall ${APP_NAME}.exe"

  CreateShortCut "$SMPROGRAMS\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
  CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0

  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "${UNINST_KEY}" "Publisher" "${COMPANY}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\${APP_EXE}"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\Uninstall ${APP_NAME}.exe"'
  WriteRegStr HKCU "${UNINST_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall ${APP_NAME}.exe" /S'
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNINST_KEY}" "EstimatedSize" "$0"
  ; Start with Windows: an existing entry is pointed at this install; the app
  ; turns it on by itself on its first run (the person can untick it in the tray).
  ReadRegStr $0 HKCU "${RUN_KEY}" "${APP_NAME}"
  ${If} $0 != ""
    WriteRegStr HKCU "${RUN_KEY}" "${APP_NAME}" '"$INSTDIR\${APP_EXE}" --hidden'
  ${EndIf}

  Call RemoveElectronApp

  ; Silent update with --force-run: open the app again afterwards.
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "--force-run" $1
  ${IfNot} ${Errors}
    Exec '"$INSTDIR\${APP_EXE}"'
  ${EndIf}
SectionEnd

Section "Uninstall"
  !insertmacro CloseApp
  Delete "$SMPROGRAMS\${APP_NAME}.lnk"
  Delete "$DESKTOP\${APP_NAME}.lnk"
  DeleteRegValue HKCU "${RUN_KEY}" "${APP_NAME}"
  DeleteRegKey HKCU "${UNINST_KEY}"
  RMDir /r "$INSTDIR"
SectionEnd
