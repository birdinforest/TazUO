#!/bin/bash
#winetricks dxsdk_jun2010
wine fxc.exe /T fx_2_0 /O3 IsometricWorld.fx
wine fxc.exe /T fx_2_0 /O3 /Fo IsometricWorld.fxc IsometricWorld.fx
wine fxc.exe /T fx_2_0 /O3 /D WORLD_PAGES=2 /Fo IsometricWorld2.fxc IsometricWorld.fx
wine fxc.exe /T fx_2_0 /O3 /D WORLD_PAGES=4 /Fo IsometricWorld4.fxc IsometricWorld.fx
wine fxc.exe /T fx_2_0 /O3 /Fo xBR.fxc xBR.fx
wine fxc.exe /T fx_2_0 /O3 /Fo FSR.fxc FSR.fx
wine fxc.exe /T fx_2_0 /O3 /Fo ScreenOverlay.fxc ScreenOverlay.fx
