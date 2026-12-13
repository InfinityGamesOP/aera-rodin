# Eksporty pakowania - tylko dla budowy rodin (AERA_BUILD_DEVICE ustawia shell przed envsetup)
if [ "${AERA_BUILD_DEVICE}" = "rodin" ]; then
    export AERA_INCLUDE_CRYPTO=true
fi
