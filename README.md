# AERA Recovery dla POCO X7 Pro (rodin) - build na GitHub Actions

Wynikiem jest jeden obraz do testu: `vendor_boot.img` - stockowy `vendor_boot` z połączonymi
plikami stockowego i AERA recovery. Pliki AERA zastępują stockowe tylko wtedy, gdy ścieżki
się pokrywają; pozostałe pliki stockowe, ramdiski PLATFORM/DLKM i DTB są zachowane.
Nie flashuj pliku `vendor_boot_aera_raw.img` ze starszych buildów - nie jest kompletnym obrazem.

## Użycie
1. Wgraj całą zawartość tego folderu do własnego repo na GitHubie.
2. Pobierz Fastboot ROM tej samej wersji HyperOS, którą masz na telefonie, wyciągnij `images/vendor_boot.img`,
   spakuj `xz -9 vendor_boot.img` i wrzuć jako `stock/vendor_boot.img.xz` (albo podaj link przy uruchomieniu).
3. Actions -> "Build AERA Recovery (POCO X7 Pro / rodin)" -> Run workflow.
4. Wynik: artefakt `AERA-rodin-vendor_boot` oraz GitHub Release.

## Testowanie / flashowanie
Najpierw zachowaj stockowe `vendor_boot.img` oraz `vbmeta.img` z dokładnie tej samej wersji
HyperOS, co system w telefonie. Odblokuj bootloader i uruchom bootloader fastboot. Sprawdź
aktywny slot:

    fastboot getvar current-slot

Flashuj tylko `vendor_boot.img` z artefaktu lub Release tego buildu na slot wskazany przez
polecenie (przykład dla slotu `a`):

    fastboot flash vendor_boot_a vendor_boot.img
    fastboot reboot recovery

Dla slotu `b` użyj `vendor_boot_b`. Nie flashuj obu slotów w ciemno. Jeśli urządzenie nie
uruchomi recovery lub systemu, przywróć stockowy obraz na tym samym slocie. Wyłączenie
weryfikacji AVB może być wymagane na niektórych konfiguracjach; tylko jeśli jest potrzebne,
użyj pasującego stockowego vbmeta:

    fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img

Nie używaj vbmeta z innej wersji systemu. Operacje fastboot i flashowanie wykonujesz na własne
ryzyko; brak testu na fizycznym urządzeniu oznacza, że działanie recovery nie jest potwierdzone.

## Co jest zweryfikowane, a co nie
- Zweryfikowane: testy jednostkowe łączenia recovery CPIO oraz zachowanie plików z rzeczywistych
  archiwów stock/AERA z buildu GitHub Actions.
- Nieweryfikowane: uruchomienie recovery na fizycznym rodinie. Udany build nie gwarantuje, że
  urządzenie uruchomi obraz. Przy błędzie budowy pobierz artefakt `build-logs` (build.log,
  error.log) i dołącz go do zgłoszenia.
- Odszyfrowanie /data na MT6899 zwykle wymaga dodatkowych bibliotek keymint ze stocka - nie jest tu załatwione.
