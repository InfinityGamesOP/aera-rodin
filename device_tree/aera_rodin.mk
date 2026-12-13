# AERA Recovery - POCO X7 Pro / Redmi Turbo 4 (rodin, MT6899)
DEVICE_PATH := device/xiaomi/rodin

ifneq ($(wildcard $(SRC_TARGET_DIR)/product/core_64_bit_only.mk),)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
else
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
endif

# Wspólna konfiguracja recovery z manifestu AERA (nazwa katalogu zależy od gałęzi manifestu)
ifneq ($(wildcard vendor/twrp/config/common.mk),)
$(call inherit-product, vendor/twrp/config/common.mk)
else ifneq ($(wildcard vendor/recovery/config/common.mk),)
$(call inherit-product, vendor/recovery/config/common.mk)
else ifneq ($(wildcard vendor/aera/config/common.mk),)
$(call inherit-product, vendor/aera/config/common.mk)
endif

$(call inherit-product, $(DEVICE_PATH)/device.mk)

# AERA
AERA_INCLUDE_CRYPTO := true

PRODUCT_DEVICE       := rodin
PRODUCT_NAME         := aera_rodin
PRODUCT_BRAND        := POCO
PRODUCT_MODEL        := POCO X7 Pro
PRODUCT_MANUFACTURER := Xiaomi
PRODUCT_RELEASE_NAME := POCO X7 Pro
