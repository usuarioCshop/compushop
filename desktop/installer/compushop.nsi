; NSIS installer script for Compushop Desktop.
; Build with NSIS 3 (makensis.exe). Paths can be overridden with /D:
;   /DAPP_VERSION=1.0.0
;   /DDIST_DIR=<path to PyInstaller onedir output folder>
;   /DOUTFILE=<path to generated setup exe>
;   /DICON_FILE=<path to .ico>

Unicode true
!include "MUI2.nsh"

!ifndef APP_VERSION
  !define APP_VERSION "1.0.0"
!endif
!ifndef DIST_DIR
  !define DIST_DIR "${__FILEDIR__}\..\build\dist\CompushopDesktop"
!endif
!ifndef OUTFILE
  !define OUTFILE "${__FILEDIR__}\CompushopDesktop-Setup-${APP_VERSION}.exe"
!endif
!ifndef ICON_FILE
  !define ICON_FILE "${__FILEDIR__}\..\..\frontend\public\favicon.ico"
!endif

Name "Compushop Desktop"
Caption "Instalador de Compushop Desktop"
BrandingText "Compushop"
OutFile "${OUTFILE}"
InstallDir "$LOCALAPPDATA\Programs\Compushop Desktop"
InstallDirRegKey HKCU "Software\Compushop Desktop" "Install_Dir"
RequestExecutionLevel user
ShowInstDetails show
ShowUninstDetails show

SetCompressor /SOLID lzma
SetCompressorDictSize 64

VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "Compushop Desktop"
VIAddVersionKey "CompanyName" "Compushop"
VIAddVersionKey "FileDescription" "Instalador de Compushop Desktop"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "LegalCopyright" "Compushop"

!define MUI_ABORTWARNING
!define MUI_ICON "${ICON_FILE}"
!define MUI_UNICON "${ICON_FILE}"
!define MUI_WELCOMEPAGE_TITLE "Bienvenido a la instalación de Compushop Desktop"
!define MUI_WELCOMEPAGE_TEXT "Este asistente instalará Compushop Desktop en su equipo.$\r$\n$\r$\nLa aplicación se instalará en su carpeta de usuario y no requiere permisos de administrador.$\r$\n$\r$\nHaga clic en Siguiente para continuar."
!define MUI_FINISHPAGE_RUN "$INSTDIR\CompushopDesktop.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Ejecutar Compushop Desktop"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "English"

Section "Compushop Desktop (obligatorio)" SEC_APP
  SectionIn RO
  SetOutPath "$INSTDIR"
  File /r "${DIST_DIR}\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  CreateDirectory "$SMPROGRAMS\Compushop Desktop"
  CreateShortcut "$SMPROGRAMS\Compushop Desktop\Compushop Desktop.lnk" "$INSTDIR\CompushopDesktop.exe" "" "$INSTDIR\CompushopDesktop.exe" 0
  CreateShortcut "$SMPROGRAMS\Compushop Desktop\Desinstalar Compushop Desktop.lnk" "$INSTDIR\Uninstall.exe"

  WriteRegStr HKCU "Software\Compushop Desktop" "Install_Dir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "DisplayName" "Compushop Desktop"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "Publisher" "Compushop"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "DisplayIcon" "$INSTDIR\CompushopDesktop.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop" "NoRepair" 1
SectionEnd

Section "Acceso directo en el escritorio" SEC_DESKTOP
  CreateShortcut "$DESKTOP\Compushop Desktop.lnk" "$INSTDIR\CompushopDesktop.exe" "" "$INSTDIR\CompushopDesktop.exe" 0
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_APP} "Aplicación de escritorio de Compushop (obligatorio)."
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} "Crea un acceso directo a Compushop Desktop en el escritorio."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  Delete "$SMPROGRAMS\Compushop Desktop\Compushop Desktop.lnk"
  Delete "$SMPROGRAMS\Compushop Desktop\Desinstalar Compushop Desktop.lnk"
  RMDir "$SMPROGRAMS\Compushop Desktop"
  Delete "$DESKTOP\Compushop Desktop.lnk"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CompushopDesktop"
  DeleteRegKey HKCU "Software\Compushop Desktop"
SectionEnd
