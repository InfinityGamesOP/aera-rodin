# AERA Recovery dla POCO X7 Pro (rodin) - build na GitHub Actions

Wynikiem jest jeden obraz do testu: `vendor_boot.img` - stockowy `vendor_boot` z połączonymi
plikami stockowego i AERA recovery. Pliki AERA zastępują stockowe tylko wtedy, gdy ścieżki
się pokrywają; pozostałe pliki stockowe, ramdiski PLATFORM/DLKM i DTB są zachowane.
Nie flashuj pliku `vendor_boot_aera_raw.img` ze starszych buildów - nie jest kompletnym obrazem.

## Użycie
1. Wgraj całą zawartość tego folderu do własnego repo na GitHubie.
2. Pobierz dokładnie ten sam build ROM-u, który jest zainstalowany na telefonie. Dla crDroid użyj
   `vendor_boot.img` i `vbmeta.img` z tego samego pakietu crDroid; nie mieszaj obrazów HyperOS i crDroid.
   `vendor_boot.img` możesz spakować `xz -9` i umieścić jako `stock/vendor_boot.img.xz` albo podać link
   w polu `stock_vendor_boot_url`.
3. Actions -> "Build AERA Recovery (POCO X7 Pro / rodin)" -> Run workflow.
4. Wynik: artefakt `AERA-rodin-vendor_boot` oraz GitHub Release.

## Testowanie / flashowanie
Zachowaj oryginalne `vendor_boot.img` i `vbmeta.img` z dokładnie tej samej wersji ROM-u co system
w telefonie. Odblokuj bootloader i uruchom bootloader fastboot. Sprawdź aktywny slot:

    fastboot getvar current-slot

Obraz AERA ma footer AVB bez podpisu OEM. Używaj `vbmeta.img` wyłącznie z dokładnie tego samego
ROM-u co telefon. W dołączonym pakiecie crDroid `crDroidAndroid-17.0-20261206-rodin-v13.2.zip`
flagi AVB w `vbmeta.img` wynoszą `3` (weryfikacja i verity wyłączone); jeśli właśnie ten build jest
zainstalowany, nie musisz ponownie flashować vbmeta. Dla ROM-u, którego vbmeta nie ma wyłączonej
weryfikacji, wykonaj przed flashowaniem AERA:

    fastboot --disable-verity --disable-verification --slot=all flash vbmeta vbmeta.img

Następnie flashuj obraz z artefaktu:

    fastboot --slot=all flash vendor_boot vendor_boot.img
    fastboot reboot recovery

Nie używaj `vbmeta.img` z innej wersji systemu. Wyłączenie AVB obniża ochronę rozruchu. Jeśli
urządzenie nie uruchomi recovery lub systemu, przywróć oryginalne `vendor_boot.img` i `vbmeta.img`
z tej samej wersji ROM-u. Działanie recovery na fizycznym urządzeniu pozostaje niepotwierdzone,
dopóki nie przejdzie testu na telefonie.

## Co jest zweryfikowane, a co nie
- Zweryfikowane: testy jednostkowe łączenia recovery CPIO oraz zachowanie plików z rzeczywistych
  archiwów stock/AERA z buildu GitHub Actions.
- Znany problem: build z manifestu `aera-16.0` uruchamia bootloop na crDroid 17.0 (API 37).
  Nie flashuj tego wydania. W upstream manifestu AERA dostępna jest tylko gałąź `aera-16.0`;
  potrzebna jest zgodna wersja źródeł recovery albo diagnostyka logów z urządzenia.
- Nieweryfikowane: uruchomienie recovery na fizycznym rodinie w innych konfiguracjach. Udany
  build nie gwarantuje, że urządzenie uruchomi obraz.
- Odszyfrowanie /data na MT6899 zwykle wymaga dodatkowych bibliotek keymint ze stocka - nie jest tu załatwione.
