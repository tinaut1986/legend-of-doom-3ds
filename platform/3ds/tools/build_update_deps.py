#!/usr/bin/env python3
"""Build Legend of Doom's pinned 3DS updater dependencies without publishing binaries."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

root = Path(sys.argv[1]).resolve()
source = root / 'src'
source.mkdir(parents=True, exist_ok=True)
prefix = root / 'prefix'
recipe = Path(__file__).resolve().parents[1] / 'update-dependencies'
windows = os.name == 'nt'
devkit = Path(os.environ.get('DEVKITPRO', '/opt/devkitpro'))
if windows and not devkit.exists():
    # MSYS2 hands a Windows program DEVKITPRO as C:/devkitPro, but not always (an unset one).
    devkit = Path(subprocess.run(['cygpath', '-m', os.environ.get('DEVKITPRO', '/opt/devkitpro')], check=True,
                                 capture_output=True, text=True).stdout.strip())
jobs = os.environ.get('LOD3DS_JOBS', '4')


def tool_path(path):
    """A path as the MSYS2 tools see it: on Windows this script runs on a Windows Python, while
    cmake, tar and make are devkitPro's MSYS2 builds, which do not take drive-letter paths."""
    if not windows:
        return str(path)
    return subprocess.run(['cygpath', '-u', str(path)], check=True, capture_output=True,
                          text=True).stdout.strip()


def run(args, cwd=source, env=None):
    if windows:
        # A Windows Python cannot start './configure' or find MSYS2 tools by bare name.
        if args[0].startswith('./'):
            args = ['sh', *args]
        args = [shutil.which(args[0], path=(env or os.environ).get('PATH')) or args[0], *args[1:]]
        # MSYS2 gave this Python C:/devkitPro; the 3DS toolchain file reads them in cmake.
        env = dict(env or os.environ, DEVKITPRO=tool_path(devkit),
                   DEVKITARM=tool_path(devkit / 'devkitARM'))
    subprocess.run([str(x) for x in args], cwd=cwd, env=env, check=True)


def apply_patch(patch, folder):
    if shutil.which('patch'):
        run(['patch', '-p1', '-i', tool_path(patch)], folder)
    else:
        # devkitPro's MSYS2 has no patch. The folder is inside this repository's build tree,
        # where git apply would take paths from the repository root: give it a repository.
        run(['git', 'init', '-q'], folder)
        run(['git', 'apply', '-p1', tool_path(patch)], folder)


for record in json.loads((recipe / 'sources.json').read_text()):
    name = record['file']
    if not name.endswith(('.tar.gz', '.tar.xz')):
        continue
    archive = source / name
    if not archive.exists():
        with urllib.request.urlopen(record['url'], timeout=60) as response:
            archive.write_bytes(response.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != record['sha256']:
        raise SystemExit('Dependency checksum mismatch: ' + name)
    folder = {'mbedtls.tar.gz': 'mbedtls-2.28.8', 'curl.tar.xz': 'curl-8.4.0',
              'jansson.tar.gz': 'jansson-2.14'}[name]
    if not (source / folder).exists():
        run(['tar', 'xf', name])
        if folder.startswith(('curl', 'mbedtls')):
            apply_patch(recipe / (folder.split('-')[0] + '.patch'), source / folder)

mbed = source / 'mbedtls-2.28.8'
for name in ['MBEDTLS_ENTROPY_HARDWARE_ALT', 'MBEDTLS_NO_PLATFORM_ENTROPY', 'MBEDTLS_CMAC_C']:
    run(['perl', 'scripts/config.pl', 'set', name], mbed)
for name in ['MBEDTLS_SELF_TEST', 'MBEDTLS_TIMING_C']:
    run(['perl', 'scripts/config.pl', 'unset', name], mbed)
for folder, options in [
    ('mbedtls-2.28.8', ['-DENABLE_ZLIB_SUPPORT=FALSE', '-DENABLE_TESTING=FALSE', '-DENABLE_PROGRAMS=FALSE']),
    ('jansson-2.14', ['-DJANSSON_BUILD_DOCS=OFF', '-DJANSSON_BUILD_SHARED_LIBS=OFF', '-DJANSSON_WITHOUT_TESTS=ON'])
]:
    build = root / (folder + '-build')
    run(['cmake', '-S', tool_path(source / folder), '-B', tool_path(build),
         '-DCMAKE_TOOLCHAIN_FILE=' + tool_path(devkit / 'cmake/3DS.cmake'),
         '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_POLICY_VERSION_MINIMUM=3.5',
         '-DCMAKE_INSTALL_PREFIX=' + tool_path(prefix), *options,
         *filter(None, [os.environ.get('LOD3DS_CMAKE_DEPENDS_ARG')])])
    run(['cmake', '--build', tool_path(build), '--parallel', jobs])
    run(['cmake', '--install', tool_path(build)])

# Autoconf/Make need a space-free path for their library flags.
with tempfile.TemporaryDirectory(prefix='lod-update-') as temp:
    alias = Path(temp) / 'deps'
    if windows and ' ' not in str(root):
        # Symlinks need extra rights on Windows; without a space the alias is not needed.
        alias = root
    elif windows:
        raise SystemExit('The build folder has a space in its path; on Windows the updater '
                         'libraries need one without (set LOD3DS_BUILD_ROOT): ' + str(root))
    else:
        alias.symlink_to(root, target_is_directory=True)
    # Forward slashes: the compiler is a Windows program, the shell running configure is not.
    cp = alias.joinpath('prefix').as_posix()
    env = dict(os.environ)
    env.update(PATH=str(devkit / 'devkitARM/bin') + os.pathsep + env['PATH'],
               CC='arm-none-eabi-gcc', AR='arm-none-eabi-ar', RANLIB='arm-none-eabi-ranlib',
               CFLAGS='-march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft -O2 -mword-relocations -ffunction-sections -fdata-sections',
               CPPFLAGS='-D_3DS -D__3DS__ -I' + cp + '/include -I' + (devkit / 'libctru/include').as_posix(),
               LDFLAGS='-L' + cp + '/lib -L' + (devkit / 'libctru/lib').as_posix() + ' -specs=3dsx.specs', LIBS='-lctru')
    curl = alias / 'src/curl-8.4.0'
    run(['./configure', '--prefix=' + cp, '--host=arm-none-eabi', '--disable-shared', '--enable-static',
         '--disable-ipv6', '--disable-unix-sockets', '--disable-threaded-resolver', '--disable-manual',
         '--disable-pthreads', '--disable-socketpair', '--disable-ntlm-wb', '--with-mbedtls=' + cp,
         '--without-zlib', '--without-brotli', '--without-zstd', '--without-libpsl', '--without-libidn2',
         '--without-nghttp2', '--without-libssh2', '--disable-ldap', '--disable-ldaps',
         '--with-ca-bundle=romfs:/update-ca.pem'], curl, env)
    run(['make', '-C', 'lib', '-j' + jobs], curl, env)
    run(['make', '-C', 'lib', 'install'], curl, env)
    run(['make', '-C', 'include', 'install'], curl, env)
print('Updater libraries ready: ' + str(prefix))
