; Windows app uninstall (v1.1+): remove the "Start with Windows" entry the app
; adds (Electron writes it under HKCU\...\Run with the app's AppUserModelId).
; Skipped during an update: the old version's uninstaller runs then too, and
; the person's start-up choice must survive the update.
!macro customUnInstall
  ${ifNot} ${isUpdated}
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "com.premnathrail.portal"
  ${endIf}
!macroend
