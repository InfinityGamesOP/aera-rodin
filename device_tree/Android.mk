LOCAL_PATH := $(call my-dir)

ifeq ($(TARGET_DEVICE),rodin)
include $(call all-makefiles-under,$(LOCAL_PATH))
endif
