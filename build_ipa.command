#!/bin/bash
# 在 macOS 上本地出包：双击运行，或 bash build_ipa.command
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v xcodegen >/dev/null 2>&1; then
  echo "缺少 xcodegen，先执行: brew install xcodegen"
  exit 1
fi

# 图标以 base64 文本入库，构建前还原为 png
base64 -D -i Resources/icon-1024.png.b64 -o Resources/Assets.xcassets/AppIcon.appiconset/icon-1024.png
ls -l Resources/Assets.xcassets/AppIcon.appiconset/icon-1024.png

xcodegen generate --spec project.yml --project .

xcodebuild \
  -project HEIMA.xcodeproj \
  -scheme HEIMA \
  -configuration Release \
  -sdk iphoneos \
  -derivedDataPath build \
  CODE_SIGNING_ALLOWED=NO \
  CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY="" \
  CODE_SIGN_ENTITLEMENTS="" \
  ONLY_ACTIVE_ARCH=NO \
  ARCHS=arm64 \
  build

APP="build/Build/Products/Release-iphoneos/HEIMA.app"
test -d "$APP"

rm -rf out
mkdir -p out/Payload
cp -R "$APP" out/Payload/
find out/Payload -name "*.dSYM" -prune -exec rm -rf {} +

cd out
zip -qry "黑马竞价.ipa" Payload
cd ..

echo "--------------------------------------------------"
echo "IPA: $(pwd)/out/黑马竞价.ipa"
echo "大小: $(du -h out/黑马竞价.ipa | cut -f1)"
echo "--------------------------------------------------"
