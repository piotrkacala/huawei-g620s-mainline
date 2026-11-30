#!/bin/sh
# Run pmbootstrap 3.12.1 in a privileged container (needs chroot, loop devices, binfmt_misc).
#
# G620S_WORK     work directory (default ~/g620s-work) holding:
#   pmbootstrap/   git clone of pmbootstrap at tag 3.12.1
#   pmos-work/     pmbootstrap work directory (chroots, packages, pmaports clone)
#   pmos-config/   pmbootstrap configuration
#   pmos-out/      exported files
# G620S_SSH_KEY  public key put into the image through ssh_key_glob, if the file exists
#                (default ~/.ssh/g620s_ed25519.pub; a key made for the phone, not your main one)
work="${G620S_WORK:-$HOME/g620s-work}"
key="${G620S_SSH_KEY:-$HOME/.ssh/g620s_ed25519.pub}"
keymount=""
[ -f "$key" ] && keymount="-v $key:/home/pmos/ssh-keys/g620s_ed25519.pub:ro"
exec docker run --rm -i --privileged \
  -v "$work/pmbootstrap:/opt/pmbootstrap:ro" \
  -v "$work/pmos-work:/home/pmos/.local/var/pmbootstrap" \
  -v "$work/pmos-config:/home/pmos/.config" \
  -v "$work/pmos-out:/out" \
  -v /dev:/dev \
  $keymount \
  g620s-pmos:1 python3 /opt/pmbootstrap/pmbootstrap.py "$@"
