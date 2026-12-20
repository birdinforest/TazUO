fxc.exe /T fx_2_0 /O3 IsometricWorld.fx
fxc.exe /T fx_2_0 /O3 /Fo IsometricWorld.fxc IsometricWorld.fx
fxc.exe /T fx_2_0 /O3 /D WORLD_PAGES=2 /Fo IsometricWorld2.fxc IsometricWorld.fx
fxc.exe /T fx_2_0 /O3 /D WORLD_PAGES=4 /Fo IsometricWorld4.fxc IsometricWorld.fx
fxc.exe /T fx_2_0 /O3 /Fo xBR.fxc xBR.fx
fxc.exe /T fx_2_0 /O3 /Fo FSR.fxc FSR.fx
fxc.exe /T fx_2_0 /O3 /Fo ScreenOverlay.fxc ScreenOverlay.fx

pause