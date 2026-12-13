# AERA Recovery dla POCO X7 Pro (rodin) - build na GitHub Actions

Wynik: `vendor_boot.img` = Twój stockowy vendor_boot z podmienionym fragmentem recovery na AERA.
Ramdyski platformy/DLKM i DTB zostają stockowe, więc zwykły start Androida nie jest ruszany.

## Użycie
1. Wgraj całą zawartość tego folderu do własnego repo na GitHubie.
2. Pobierz Fastboot ROM tej samej wersji HyperOS, którą masz na telefonie, wyciągnij `images/vendor_boot.img`,
   spakuj `xz -9 vendor_boot.img` i wrzuć jako `stock/vendor_boot.img.xz` (albo podaj link przy uruchomieniu).
3. Actions -> "Build AERA Recovery (POCO X7 Pro / rodin)" -> Run workflow.
4. Wynik: artefakt `AERA-rodin-vendor_boot` oraz GitHub Release.

## Flashowanie
Najpierw zachowaj stockowy vendor_boot. Potem:
    fastboot flash vendor_boot vendor_boot.img
    fastboot reboot recovery
Jeśli telefon nie wstaje, wgraj stockowy vendor_boot z powrotem. Może być potrzebne wyłączenie weryfikacji
vbmeta (`fastboot flash vbmeta --disable-verity --disable-verification vbmeta.img` ze stockowym vbmeta).

## Co jest zweryfikowane, a co nie
- Zweryfikowane: skrypty `tools/` (wyciąganie danych ze stocka i składanie vendor_boot) przetestowane na
  sztucznych obrazach vendor_boot v4.
- NIE zweryfikowane: kompilacja AERA z tym drzewem i działanie na prawdziwym rodinie. Drzewo jest napisane
  na podstawie dokumentacji AERA i publicznych informacji o rodinie. Przy błędzie budowy pobierz artefakt
  `build-logs` (build.log, error.log) - na ich podstawie poprawia się BoardConfig.mk / device.mk.
- Odszyfrowanie /data na MT6899 zwykle wymaga dodatkowych bibliotek keymint ze stocka - nie jest tu załatwione.
