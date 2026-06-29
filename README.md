pip install qrcode[pil] pillow

# Plain QR
python main.py "https://www.nerdpace.com" -o qr_nerdpace.png

# With centered logo
python main.py "https://www.nerdpace.com" -o qr_branded.png --logo logo.png

# Tweak size/colors
python main.py "https://www.nerdpace.com" -o qr.png --logo logo.png --logo-size 0.22 --fill "#a94444"