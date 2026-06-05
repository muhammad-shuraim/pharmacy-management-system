@echo off
echo ================================================
echo  Installing required libraries...
echo ================================================
echo.
echo [1/3] Installing Excel support...
pip install openpyxl

echo.
echo [2/3] Installing PDF support...
pip install reportlab

echo.
echo [3/3] Installing QR Code support...
pip install "qrcode[pil]" pillow

echo.
echo ================================================
echo  All done! Close this window and run the app.
echo ================================================
pause
