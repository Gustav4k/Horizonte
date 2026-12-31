; makensis -DORIG=pasta_do_jogo -DSAI=arquivo.exe -DVER=2.0.0 instala.nsi
; --updated: chamado por um atualizador (o do jogo ou o do Horizonte 1.x), só mostra o andamento; --force-run: abre o jogo no fim
Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
Name "Horizon"
OutFile "${SAI}"
InstallDir "$LOCALAPPDATA\Programs\HorizonteUnreal"
!define REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\HorizonteUnreal"
InstallDirRegKey HKCU "${REG}" "InstallLocation"
RequestExecutionLevel user
SetCompressor lzma
Var Atualiza
!define MUI_ICON "..\..\Build\Windows\Application.ico"
!define MUI_FINISHPAGE_RUN "$INSTDIR\Horizonte.exe"
!define MUI_PAGE_CUSTOMFUNCTION_PRE PulaSeAtualiza
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_PAGE_CUSTOMFUNCTION_PRE PulaSeAtualiza
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
; o Windows escolhe; fora dessas duas vale a primeira
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "PortugueseBR"
LangString Espera ${LANG_ENGLISH} "Waiting for Horizon to close..."
LangString Espera ${LANG_PORTUGUESEBR} "Esperando o Horizon fechar..."
LangString Feche ${LANG_ENGLISH} "Close Horizon to continue the installation."
LangString Feche ${LANG_PORTUGUESEBR} "Feche o Horizon para continuar a instalação."
LangString Aberto ${LANG_ENGLISH} "Horizon is still running."
LangString Aberto ${LANG_PORTUGUESEBR} "O Horizon continua aberto."
Function .onInit
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "--updated" $1
  ${IfNot} ${Errors}
    StrCpy $Atualiza 1
    SetSilent normal
  ${EndIf}
FunctionEnd
Function PulaSeAtualiza
  ${If} $Atualiza == 1
    Abort
  ${EndIf}
FunctionEnd
Section
  SetOutPath "$INSTDIR"
  ; com o jogo aberto os arquivos não podem ser trocados: espera ele fechar
  StrCpy $2 0
  ${Do}
    ${IfNot} ${FileExists} "$INSTDIR\Horizonte\Binaries\Win64\Horizonte-Win64-Shipping.exe"
      ${Break}
    ${EndIf}
    ClearErrors
    FileOpen $1 "$INSTDIR\Horizonte\Binaries\Win64\Horizonte-Win64-Shipping.exe" a
    ${IfNot} ${Errors}
      FileClose $1
      ${Break}
    ${EndIf}
    DetailPrint "$(Espera)"
    Sleep 1000
    IntOp $2 $2 + 1
    ${If} $2 > 60
      MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(Feche)" /SD IDCANCEL IDRETRY tentar
      Abort "$(Aberto)"
      tentar:
      StrCpy $2 0
    ${EndIf}
  ${Loop}
  SetCompress off ; o pacote da Unreal já vem comprimido
  File /r /x *.exe /x *.dll /x *.pak /x d3d12SDKLayers.dll "${ORIG}\*.*"
  SetCompress auto
  File /r /x *.ucas /x *.utoc /x d3d12SDKLayers.dll /x vc_redist.arm64.exe "${ORIG}\*.*"
  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  ; até a 2.0.4 o jogo se chamava Horizonte
  Delete "$DESKTOP\Horizonte (Unreal).lnk"
  Delete "$SMPROGRAMS\Horizonte (Unreal).lnk"
  CreateShortcut "$DESKTOP\Horizon.lnk" "$INSTDIR\Horizonte.exe"
  CreateShortcut "$SMPROGRAMS\Horizon.lnk" "$INSTDIR\Horizonte.exe"
  WriteRegStr HKCU "${REG}" "DisplayName" "Horizon"
  WriteRegStr HKCU "${REG}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${REG}" "Publisher" "Gustav4k"
  WriteRegStr HKCU "${REG}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${REG}" "DisplayIcon" "$INSTDIR\Horizonte.exe"
  WriteRegStr HKCU "${REG}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
  ${If} $Atualiza == 1
    ; quem veio do 1.x: a versão antiga sai, senão baixaria esta de novo toda vez que abrisse (as preferências dela ficam)
    ${If} ${FileExists} "$LOCALAPPDATA\Programs\horizonte\Uninstall Horizonte.exe"
      ExecWait '"$LOCALAPPDATA\Programs\horizonte\Uninstall Horizonte.exe" /S'
    ${EndIf}
    ${GetParameters} $0
    ClearErrors
    ${GetOptions} $0 "--force-run" $1
    ${IfNot} ${Errors}
      Exec '"$INSTDIR\Horizonte.exe"'
    ${EndIf}
    SetAutoClose true
  ${EndIf}
SectionEnd
Section "Uninstall"
  ; só o que o instalador pôs: se a pessoa escolheu uma pasta com outras coisas, elas ficam
  RMDir /r "$INSTDIR\Engine"
  RMDir /r "$INSTDIR\Horizonte"
  Delete "$INSTDIR\Horizonte.exe"
  Delete "$INSTDIR\NOTICES.txt"
  Delete "$INSTDIR\Manifest_*.txt"
  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\Horizon.lnk"
  Delete "$SMPROGRAMS\Horizon.lnk"
  DeleteRegKey HKCU "${REG}"
SectionEnd
