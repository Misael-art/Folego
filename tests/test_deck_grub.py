"""Sanitised BigLinux 10_linux samples. These tests never access /boot."""
import pytest

from folego.core.deck_grub import environment, menu, pair, Unproven

OLD = "6.18.63-3-MANJARO"
IMAGE = "vmlinuz-6.18-x86_64"
NEW = "7.3.11-10-big"
TARGET = "vmlinuz-linux-big73"
SUB = "gnulinux-advanced-111-222"
SAVED = SUB + ">gnulinux-" + OLD + " x64-advanced-111-222"


def entry(image, version, simple=False):
    key = "simple" if simple else version + " x64-advanced"
    indent = "" if simple else "\t"
    body = [
        f"menuentry 'BigLinux' --class os $menuentry_id_option 'gnulinux-{key}-111-222' {{",
        "  load_video",
        f"  linux  /@/boot/{image} root=UUID=111-222 rw rootflags=subvol=@ quiet",
        "  initrd /@/boot/amd-ucode.img /@/boot/initramfs-" + image[8:] + ".img",
        "}",
    ]
    return "\n".join(indent + line for line in body)


def config(installed=True):
    return """if [ -s $prefix/grubenv ]; then
  load_env
fi
if [ "${next_entry}" ] ; then
  set default="${next_entry}"
else
  set default="${saved_entry}"
fi
  menuentry_id_option="--id"
  set timeout_style=menu
  set timeout=5
### BEGIN /etc/grub.d/10_linux ###
""" + "\n".join((
        entry(TARGET, NEW, True) if installed else entry(IMAGE, OLD, True),
        f"submenu 'Opções avançadas' $menuentry_id_option '{SUB}' {{",
        "\tmenuentry 'Voltar' --class return-main { configfile $prefix/grub.cfg }",
        entry(TARGET, NEW) if installed else "",
        entry(IMAGE, OLD), "}", "### END /etc/grub.d/10_linux ###",
    ))


def test_only_selects_the_verified_pair_and_main_entry_of_the_old_menu():
    before, simple = menu(config(False), IMAGE, OLD)
    assert before.selector == SAVED and simple == "gnulinux-simple-111-222"
    fallback, target = pair(config(), IMAGE, OLD, TARGET, NEW)
    assert fallback == before
    assert target.selector == SAVED.replace(OLD, NEW)
    assert target.root == ("root=UUID=111-222", "rootflags=subvol=@")
    assert target.microcode == ("amd-ucode.img",)
    assert menu(config(), IMAGE, OLD)[1] == ""
    other = "menuentry 'other' --id 'other' { }\n" + config(False)
    assert menu(other, IMAGE, OLD)[1] == ""
    assert environment("") == ""
    assert environment("saved_entry=" + SAVED + "\n") == SAVED


@pytest.mark.parametrize("change", [
    ("saved_entry", "other"),
    ("load_env", "skip"),
    ("menuentry_id_option=\"--id\"", ""),
    (NEW + " x64-advanced", NEW + " x64-recovery"),
    ("/@/boot/initramfs-linux-big73.img", "/@/boot/initramfs-linux-big73-fallback.img"),
    ("root=UUID=111-222", "quiet"),
    ("linux  ", "linux /bogus \n  linux  "),
    ("/@/boot/vmlinuz-linux-big73", "/@/boot/../vmlinuz-linux-big73"),
    (entry(TARGET, NEW), entry(TARGET, NEW) * 2),
    (entry(TARGET, NEW), entry(TARGET, NEW).replace("subvol=@", "subvol=other")),
    (entry(IMAGE, OLD), entry(IMAGE, OLD).replace("amd-ucode", "intel-ucode")),
    ("### END /etc/grub.d/10_linux ###", ""),
])
def test_reject_unknown_or_ambiguous_boot(change):
    assert change[0] in config()
    with pytest.raises(Unproven):
        pair(config().replace(*change), IMAGE, OLD, TARGET, NEW)


@pytest.mark.parametrize("text", ["invalid", "saved_entry=a\nsaved_entry=b", "next_entry=other",
                                  "boot_once=1", "prev_saved_entry=other", "recordfail=1"])
def test_pending_boot_is_preserved(text):
    with pytest.raises(Unproven):
        environment(text)
