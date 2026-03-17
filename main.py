#parsuj dane podane jako parametr

import argparse
import os
import sys
import math
import numpy as np
import cv2
import tkinter as tk

if len(sys.argv) < 2:
    print(f"Użycie: {os.path.basename(sys.argv[0])} --<path>")
    sys.exit(0)

# parser = argparse.ArgumentParser(description="Parsing argument")
# parser.add_argument("--video", type=str)
# args = parser.parse_args()

# video = args.video

# #weryfikuj scieżkę czy jest plikiem

# if not os.path.isfile(video):
#     print("Proszę podaj prawidłową scieżkę do pliku.")
#     sys.exit(0)

saturation_lower = 160
value_lower = 90
hue_lower = 10    
hue_upper = 160

def buduj_maske_czerwieni(bgr: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    lower_bound1 = np.array([0, saturation_lower, value_lower], dtype=np.uint8)
    upper_bound1 = np.array([hue_lower, 255, 255], dtype=np.uint8)
    
    lower_bound2 = np.array([hue_upper, saturation_lower, value_lower], dtype=np.uint8)
    upper_bound2 = np.array([179, 255, 255], dtype=np.uint8)
    
    mask1 = cv2.inRange(hsv, lower_bound1, upper_bound1)
    mask2 = cv2.inRange(hsv, lower_bound2, upper_bound2)
    
    mask = mask1 + mask2
    
    kernel = np.ones((9, 9), dtype=np.uint8)
    
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    
    return mask

def obiekt_z_momentow(maska_0_255: np.ndarray, min_pole: float = 300.0):
    M = cv2.moments(maska_0_255)
    
    if M['m00'] < min_pole:
        return None
    
    cx = int(M['m10']//M['m00'])
    cy = int(M['m01']//M['m00'])
    pixel_area = M['m00']/255
    r = int(math.sqrt(pixel_area/math.pi))
    
    return (cx, cy), M['m00'], r


def rysuj_paski_odchylenia(img: np.ndarray, cx: int, szerokosc: int, y: int = 90, wysokosc_paska: int = 16, margines: int = 10):
    h, w = img.shape[:2]
    center_x = w//2
    width = cx - center_x
    cv2.rectangle(img, (0, y), (szerokosc, y+wysokosc_paska), (255, 255, 255), -1)
    cv2.line(img, (center_x, y), (center_x, y+wysokosc_paska), (0, 0, 255))
    cv2.rectangle(img, (center_x, y+margines), (center_x+width, y+wysokosc_paska-margines), (255, 0, 0), -1)
    
def main() -> int:

    parser = argparse.ArgumentParser(description="LAB1: Detekcja czerwonego obiektu (momenty + bars)")

    parser.add_argument("--video", required=True, help="Ścieżka do pliku wideo, np. sample.mp4")
    
    parser.add_argument("--min-pole", type=float, default=300.0, help="Minimalne pole obiektu [px^2]")
    
    args = parser.parse_args()
    
    
    #weryfikuj scieżkę czy jest plikiem

    if not os.path.isfile(args.video):
        print("Proszę podaj prawidłową scieżkę do pliku.")
        sys.exit(0)
    
    
    cap = cv2.VideoCapture(args.video)
    
    if not cap.isOpened():
    
        print(f"BŁĄD: Nie można otworzyć pliku wideo: {args.video}", file=sys.stderr)
        
        return 1
    
    
    #fps = cap.get(cv2.CAP_PROP_FPS)
    fps = 260
    
    opoznienie_ms = int(1000 / fps) if fps and fps > 1e-3 else 20
    
    #Ustawianie okien
    
    ok, klatka = cap.read()
    if not ok:
            return 1
    h, w = klatka.shape[:2]
    
    root = tk.Tk()
    
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    
    cv2.namedWindow("Obraz przetworzony (maska po HSV + morfologia)", cv2.WINDOW_NORMAL)
    cv2.namedWindow("Obraz oryginalny (sledzenie + odchylenie)", cv2.WINDOW_NORMAL)
    
    cv2.resizeWindow("Obraz przetworzony (maska po HSV + morfologia)", screen_w//2, screen_h//2)
    cv2.resizeWindow("Obraz oryginalny (sledzenie + odchylenie)", screen_w//2, screen_h//2)
    
    cv2.moveWindow("Obraz przetworzony (maska po HSV + morfologia)", 0, 0)
    cv2.moveWindow("Obraz oryginalny (sledzenie + odchylenie)", screen_w//2, 0)
    
    def callback(x):
        global saturation_lower
        global value_lower
        global hue_lower
        global hue_upper
        saturation_lower = max(0, cv2.getTrackbarPos("saturation level", "Obraz przetworzony (maska po HSV + morfologia)"))
        value_lower = max(0, cv2.getTrackbarPos("value level", "Obraz przetworzony (maska po HSV + morfologia)"))
        hue_lower = max(0, cv2.getTrackbarPos("hue lower bound level", "Obraz przetworzony (maska po HSV + morfologia)"))
        hue_upper = max(0, cv2.getTrackbarPos("hue upper bound level", "Obraz przetworzony (maska po HSV + morfologia)"))
    
    cv2.createTrackbar("saturation level", "Obraz przetworzony (maska po HSV + morfologia)", 139, 255, callback)
    cv2.createTrackbar("value level", "Obraz przetworzony (maska po HSV + morfologia)", 66, 255, callback)
    cv2.createTrackbar("hue lower bound level", "Obraz przetworzony (maska po HSV + morfologia)", 7, 179, callback)
    cv2.createTrackbar("hue upper bound level", "Obraz przetworzony (maska po HSV + morfologia)", 160, 179, callback)
    
    out = cv2.VideoWriter("output.mp4", cv2.VideoWriter_fourcc(*'mp4v'), 30.0, (w, h))
    
    is_loop = False
    
    while True:
        
        if not is_loop:
            ok, klatka = cap.read()
            
            if not ok:
            
                break
            
            
            h, w = klatka.shape[:2]
            
            x_srodek = w // 2
        
       
        maska = buduj_maske_czerwieni(klatka)
            
        centrum, pole, promien = obiekt_z_momentow(maska, min_pole=args.min_pole)
            
            
        # Okno 2: przetworzone i progowane (maska)
            
            
        cv2.imshow("Obraz przetworzony (maska po HSV + morfologia)", maska)
            
            
        # Okno 1: oryginał + oznaczenia
            
        wiz = klatka.copy()
            
            
        # Linia środka kadru (pomocniczo)
            
        cv2.line(wiz, (x_srodek, 0), (x_srodek, h), (255, 255, 255), 1)
        
        
        if centrum is not None:
            
            cx, cy = centrum
            odchylenie = cx - x_srodek
            
            
            # Okrąg obejmujący obiekt (promień z pola, założenie: koło)
                
            cv2.circle(wiz, (cx, cy), max(promien, 1), (0, 0, 255), 2)
                
            cv2.circle(wiz, (cx, cy), 3, (0, 0, 255), -1)
                
                
            # Paski odchylenia (bars)
                
            rysuj_paski_odchylenia(wiz, cx=cx, szerokosc=w, y=40, wysokosc_paska=16)
        
        
        
        cv2.imshow("Obraz oryginalny (sledzenie + odchylenie)", wiz)
            
        if not is_loop:
            out.write(wiz)
        
        klawisz = cv2.waitKey(opoznienie_ms) & 0xFF
        if klawisz == ord('l'):
            is_loop = not is_loop
        if klawisz in (ord("q"), 27): # q lub ESC
        
            break
    
    
    cap.release()
    out.release()
    cv2.destroyAllWindows()
    
    return 0
    
    
    
if __name__ == "__main__":
    
    raise SystemExit(main())
    
    