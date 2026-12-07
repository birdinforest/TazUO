# Britain land native atlas and draw probe

Run from the repository root with a macOS arm64 debug build. The probe calls the TazUO land loader and FNA batcher in an independent application directory, using real map coordinates and a fixed direction light. Slope lighting uses an upward normal.

    build_dir="$PWD/bin/Debug/net10.0/osx-arm64"
    candidate="$PWD/art/item/britain-base-city-land-v1"
    map_file="/path/to/base/map1.mul"
    stage="$(mktemp -d)"
    dotnet build tools/britain-land/gpu/Check.csproj -p:TazBuild="$build_dir" -p:BaseIntermediateOutputPath="$stage/obj/" -o "$stage/app"
    mkdir -p "$stage/app/Data/WorldMaterials"
    cp -R "$candidate/SkaraHD" "$stage/app/Data/WorldMaterials/"
    for lib in "$build_dir"/*.dylib; do ln -s "$lib" "$stage/app/"; done
    dotnet "$stage/app/Check.dll" "$build_dir" "$candidate" "$map_file" "$stage/frames"

For fallbacks, rename files in the staged copy and use a hyphen as the screenshot directory argument. Missing road-44.png selects 176 px. Removing road-far.png additionally verifies reuse of near albedo. Removing road.png additionally verifies the original art fallback.
