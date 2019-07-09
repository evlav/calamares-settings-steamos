#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# === This file is part of Calamares - <https://github.com/calamares> ===
#
#   Copyright 2014, Aurélien Gâteau <agateau@kde.org>
#   Copyright 2014, Anke Boersma <demm@kaosx.us>
#   Copyright 2014, Daniel Hillenbrand <codeworkx@bbqlinux.org>
#   Copyright 2014, Benjamin Vaudour <benjamin.vaudour@yahoo.fr>
#   Copyright 2014, Kevin Kofler <kevin.kofler@chello.at>
#   Copyright 2015-2018, Philip Mueller <philm@manjaro.org>
#   Copyright 2016-2017, Teo Mrnjavac <teo@kde.org>
#   Copyright 2017, Alf Gaida <agaida@siduction.org>
#   Copyright 2017-2019, Adriaan de Groot <groot@kde.org>
#   Copyright 2017, Gabriel Craciunescu <crazy@frugalware.org>
#   Copyright 2017, Ben Green <Bezzy1999@hotmail.com>
#   Copyright 2019, Collabora Ltd <arnaud.ferraris@collabora.com>
#
#   Calamares is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   Calamares is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with Calamares. If not, see <http://www.gnu.org/licenses/>.

import libcalamares
import os
import shutil
import subprocess

from libcalamares.utils import check_target_env_call

import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext

def pretty_name():
    return _("Installing SteamOS bootloader.")

def get_device_and_partition(device):
    basedevice = ""
    partnum = ""
    partition = os.path.basename(device)
    tmp = partition
    identify_number = True
    while len(tmp) > 0:
        if identify_number:
            if tmp[-1:].isnumeric():
                partnum = tmp[-1:] + partnum
                tmp = tmp[:-1]
                continue
            else:
                identify_number = False
        devicepath = os.path.join("/dev", tmp)
        if os.path.exists(devicepath):
            basedevice = devicepath
            libcalamares.utils.debug("Base device for {0} is {1} (part #{2})".format(device, basedevice, partnum))
            break
        tmp = tmp[:-1]

    return basedevice, partnum

def efi_label():
    branding = libcalamares.globalstorage.value("branding")
    efi_bootloader_id = branding["bootloaderEntryName"]
    file_name_sanitizer = str.maketrans(" /", "_-")
    return efi_bootloader_id.translate(file_name_sanitizer)

def vfat_lookup(parent, name):
    '''
    VFAT can be tricky, as it is case-insensitive, but stores filenames in a
    case-sensitive way.
    This function returns a filename with the proper case in order to avoid errors
    '''
    for candidate in os.listdir(parent):
        if name.lower() == candidate.lower():
            return os.path.join(parent, candidate)
    return os.path.join(parent, name)

def run():
    efidev = str()
    veritydev = str()
    rootdev = str()
    roothash = str()
    partitions = libcalamares.globalstorage.value("partitions")
    rootpath = libcalamares.globalstorage.value("rootMountPoint")
    bootloader_name = efi_label()

    # Identify important devices
    for part in partitions:
        if part["mountPoint"] == "/efi":
            efidev = os.path.realpath(part["device"])
        if part["mountPoint"] == "/tmp/verity-A":
            veritydev = os.path.realpath(part["device"])
        if part["mountPoint"] == "/":
            rootdev = os.path.realpath(part["device"])

    libcalamares.utils.debug("Installing to " + efidev)

    # Find out GRUB directory path relative to the host system
    target_efi = os.path.join(rootpath, "efi")
    target_efi_dir = vfat_lookup(target_efi, "EFI")
    if not os.path.exists(target_efi_dir):
        os.makedirs(target_efi_dir)
    target_grub_dir = vfat_lookup(target_efi_dir, bootloader_name.lower())
    if not os.path.exists(target_grub_dir):
        os.makedirs(target_grub_dir)

    # Remove existing /efi/SteamOS directory if any, and create an empty one
    # (a script used here requires that /efi/SteamOS/partitions doesn't exist)
    target_steamos_dir = vfat_lookup(target_efi, bootloader_name)
    if os.path.exists(target_steamos_dir):
        shutil.rmtree(target_steamos_dir)
    target_steamos_dir = os.path.join(target_efi, bootloader_name)
    os.makedirs(target_steamos_dir)

    # Install chainloader
    check_target_env_call(["steamcl-install", "--force-extra-removable"])

    # Create partition definitions
    efi_disk, efi_partnum = get_device_and_partition(efidev)
    check_target_env_call(["steamos-partitions-make-definitions", "--outdir",
                            os.path.join("/efi", bootloader_name, "partitions"),
                            efi_disk, "A", "B"])

    # Generate a default SteamOS bootconf file
    ret = subprocess.run(["steamos-bootconf"], capture_output=True, text=True)
    if ret.returncode == 0:
        bootconf = open(vfat_lookup(target_steamos_dir, "bootconf"), "w")
        bootconf.write(ret.stdout)
        bootconf.close()

    # Install GRUB binary
    root_disk, root_partnum = get_device_and_partition(rootdev)
    ret = subprocess.run(["grub-mkimage", "--format=x86_64-efi",
                          "--output=" + vfat_lookup(target_grub_dir, "grubx64.efi"),
                          "--prefix=(,gpt" + root_partnum + ")/boot/grub",
                          "ext2", "part_gpt"])

    # Check whether we are using an atomic and retrieve the value of 'roothash' if present
    cmdline = open("/proc/cmdline", "r")
    cmdargs = cmdline.read().split(" ")
    for line in cmdargs:
        if "roothash" in line:
            roothash = line.split("=")[1]
            break

    if roothash:
        # Install grub.cfg snippet for atomic images
        ret = subprocess.run(["steamos-partitions-make-grubcfg",
                              "--efi", efidev, "--verity", veritydev,
                              "--rootfs", rootdev, "--roothash", roothash],
                             capture_output=True, text=True)
        if ret.returncode == 0:
            grubcfg = open(vfat_lookup(target_grub_dir, "grub.cfg"), "w")
            grubcfg.write(ret.stdout)
            grubcfg.close()

    else:
        # Generate updated GRUB config file
        os.makedirs(os.path.join(rootpath, "var", "lib", "grub", "ucf"), exist_ok=True)
        os.environ["GRUB_DISABLE_OS_PROBER"] = "true"
        check_target_env_call(["update-grub"])

    return None
