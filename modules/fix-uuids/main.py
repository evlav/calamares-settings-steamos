#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# === This file is part of Calamares - <https://github.com/calamares> ===
#
#   Copyright 2019-2020, Collabora Ltd <arnaud.ferraris@collabora.com>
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
import subprocess

import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext

PART_TYPES = {
    "esp":    "c12a7328-f81f-11d2-ba4b-00a0c93ec93b",
    "efi":    "ebd0a0a2-b9e5-4433-87c0-68b6b72699c7",
    "verity": "2c7357ed-ebd2-46d9-aec1-23d437ec2bf5",
    "rootfs": "4f68bce3-e8cd-4db1-96e7-fbcaf984b709",
    "var":    "0fc63daf-8483-4772-8e79-3d69d8477de4",
    "home":   "933ac7e1-2eb4-4f13-b844-0e14e2aef915"
}

def pretty_name():
    return _("Setting partitions attributes.")

def get_partition_type(label):
    for type in PART_TYPES:
        if type in label:
            return type

    return None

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
        libcalamares.utils.debug("Got number {0} for device {1}".format(partnum, partition))
        libcalamares.utils.debug("Base device is {0}".format(tmp))
        devicepath = os.path.join("/dev", tmp)
        if os.path.exists(devicepath):
            basedevice = devicepath
            break
        tmp = tmp[:-1]

    return basedevice, partnum

def run():
    partitions = libcalamares.globalstorage.value("partitions")

    # Make sure every partition change has been taken into account
    ret = subprocess.run(["partprobe"])
    if ret.returncode != 0:
        return (_("Failed to reread partition table"),
                _("partprobe exited with {}").format(ret.returncode))

    for part in partitions:
        if not part["mountPoint"]:
            continue

        label = None
        if "source" in part:
            ret = subprocess.run(["blkid", "-o", "value", "-s", "PARTLABEL", part["source"]],
                                 capture_output=True, text=True)
            if ret.returncode == 0:
                # Get source partition label
                label = ret.stdout.rstrip()
            else:
                return (_("Failed to get partition label"),
                        _("blkid exited with {}: \"{}\"").format(ret.returncode, ret.stderr.rstrip()))
        else:
            ret = subprocess.run(["blkid", "-o", "value", "-s", "LABEL", part["device"]],
                                 capture_output=True, text=True)
            if ret.returncode == 0:
                label = ret.stdout.rstrip()

                # Labels for FAT partitions are fully uppercase, we need to tranform
                # the first part (before "-A" or "-B")
                if "fat" in part["fsName"] and len(label) > 2:
                    label = label[:-2].lower() + label[-2:]
            else:
                return (_("Failed to get filesystem label for device {}").format(part["device"]),
                        _("blkid exited with {}: \"{}\"").format(ret.returncode, ret.stderr.rstrip()))

        # Set destination partition attributes
        device, partnum = get_device_and_partition(part["device"])
        if label is not None:
            if len(label) == 0 and "esp" in part["mountPoint"]:
                label = "esp"
            ret = subprocess.run(["sfdisk", "--part-label", device, partnum, label])
            if ret.returncode != 0:
                return (_("Failed to set partition label"),
                        _("sfdisk exited with {}: \"{}\"").format(ret.returncode))

            # Get partition type based on partition label
            type = get_partition_type(label)
            if type is not None:
                ret = subprocess.run(["sfdisk", "--part-type", device, partnum, PART_TYPES[type]])
                if ret.returncode != 0:
                    return (_("Failed to set partition type"),
                            _("sfdisk exited with {}: \"{}\"").format(ret.returncode))
                if "fat" in part["fsName"]:
                    ret = subprocess.run(["fatlabel", part["device"], type])
                    if ret.returncode != 0:
                        return (_("Failed to set fat label"),
                                _("fatlabel exited with {}: \"{}\"").format(ret.returncode))
                elif "ext" in part["fsName"]:
                    ret = subprocess.run(["e2label", part["device"], type])
                    if ret.returncode != 0:
                        return (_("Failed to set ext label"),
                                _("e2label exited with {}: \"{}\"").format(ret.returncode))

    return None
