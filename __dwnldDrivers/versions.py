import sys
import os
import subprocess
import struct
import platform
try:
    import requests
except ImportError as e:
    raise ImportError("Missing dependency 'requests'. Please run: pip install -r requirements.txt") from e
import urllib, time
from io import BytesIO
from zipfile import ZipFile
import tarfile
try:
    from clint.textui import progress
except ImportError as e:
    raise ImportError("Missing dependency 'clint'. Please run: pip install -r requirements.txt") from e

######## This script is only for educational purpose ########
######## use it on your own RISK ########
######## I'm not responsible for any loss or damage ########
######## caused to you using this script ########

def os_arch():
    """Return '64' or '32' using modern, cross-platform checks (no WMIC)."""
    try:
        bits = struct.calcsize("P") * 8
        return '64' if bits == 64 else '32'
    except Exception:
        # Fallback on machine string
        mach = (platform.machine() or '').lower()
        if '64' in mach or mach in ('x86_64', 'amd64', 'arm64', 'aarch64'):
            return '64'
        return '32'

def get_platform_architecture_firefox():
    if sys.platform.startswith('linux'):
        platform = 'linux'
        architecture = os_arch()
    elif sys.platform == 'darwin':
        platform = 'mac'
        architecture = 'os'
    elif sys.platform.startswith('win'):
        platform = 'win'
        architecture = os_arch()
    else:
        raise RuntimeError('Could not determine geckodriver download URL for this platform.')
    return platform, architecture

def get_platform_architecture_chrome():
    if sys.platform.startswith('linux') and sys.maxsize > 2 ** 32:
        platform = 'linux'
        architecture = '64'
    elif sys.platform == 'darwin':
        platform = 'mac'
        architecture = '64'
    elif sys.platform.startswith('win'):
        platform = 'win'
        architecture = '32'
    else:
        raise RuntimeError('Could not determine chromedriver download URL for this platform.')
    return platform, architecture

def get_firefox_version():
    """
    :return: the version of firefox installed on client
    """
    platform, _ = get_platform_architecture_firefox()
    if platform == 'linux':
        try:
            with subprocess.Popen(['firefox', '--version'], stdout=subprocess.PIPE) as proc:
                version = proc.stdout.read().decode('utf-8').replace('Mozilla Firefox', '').strip()
        except:
            return None
    elif platform == 'mac':
        try:
            process = subprocess.Popen(['/Applications/Firefox.app/Contents/MacOS/firefox', '--version'], stdout=subprocess.PIPE)
            version = process.communicate()[0].decode('UTF-8').replace('Mozilla Firefox', '').strip()
        except:
            return None
    elif platform == 'win':
        path1 = 'C:\\PROGRA~1\\Mozilla Firefox\\firefox.exe'
        path2 = 'C:\\PROGRA~2\\Mozilla Firefox\\firefox.exe'
        if os.path.exists(path1):
            process = subprocess.Popen([path1, '-v', '|', 'more'], stdout=subprocess.PIPE)
        elif os.path.exists(path2):
            process = subprocess.Popen([path2, '-v', '|', 'more'], stdout=subprocess.PIPE)
        else:
            return
        version = process.communicate()[0].decode('UTF-8').replace('Mozilla Firefox', '').strip()
    else:
        return
    return version


def get_chrome_version():
    """
    :return: the version of chrome installed on client
    """
    platform, _ = get_platform_architecture_chrome()
    if platform == 'linux':
        try:
            with subprocess.Popen(['google-chrome', '--version'], stdout=subprocess.PIPE) as proc:
                version = proc.stdout.read().decode('utf-8').replace('Chromium', '').strip()
                version = version.replace('Google Chrome', '').strip()
        except:
            return None
    elif platform == 'mac':
        try:
            process = subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--version'], stdout=subprocess.PIPE)
            version = process.communicate()[0].decode('UTF-8').replace('Google Chrome', '').strip()
        except:
            return None
    elif platform == 'win':
        def query_reg(paths, value='version'):
            for p in paths:
                try:
                    process = subprocess.Popen(
                        ['reg', 'query', p, '/v', value],
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL
                    )
                    out = process.communicate()[0].decode('UTF-8', errors='ignore').strip()
                    parts = out.split()
                    if parts:
                        ver = parts[-1]
                        if any(ch.isdigit() for ch in ver):
                            return ver
                except Exception:
                    continue
            return None
        version = query_reg([
            'HKEY_CURRENT_USER\\Software\\Google\\Chrome\\BLBeacon',
            'HKEY_LOCAL_MACHINE\\SOFTWARE\\Google\\Chrome\\BLBeacon',
            'HKEY_LOCAL_MACHINE\\SOFTWARE\\WOW6432Node\\Google\\Chrome\\BLBeacon',
        ])
        if version is None:
            return None
    else:
        return
    try:
        version = version.split(' ')[0]
    except:
        pass
    return version


def get_edge_version():
    """
    :return: the version of Microsoft Edge installed on client (Windows only)
    """
    if not sys.platform.startswith('win'):
        return None
    def query_reg(paths, value='version'):
        for p in paths:
            try:
                process = subprocess.Popen(
                    ['reg', 'query', p, '/v', value],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL
                )
                out = process.communicate()[0].decode('UTF-8', errors='ignore').strip()
                parts = out.split()
                if parts:
                    ver = parts[-1]
                    if any(ch.isdigit() for ch in ver):
                        return ver
            except Exception:
                continue
        return None
    # Try user and machine hives
    version = query_reg([
        'HKEY_CURRENT_USER\\Software\\Microsoft\\Edge\\BLBeacon',
        'HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Edge\\BLBeacon',
        'HKEY_LOCAL_MACHINE\\SOFTWARE\\WOW6432Node\\Microsoft\\Edge\\BLBeacon',
    ])
    return version

def get_latest_geckodriver_version():
    """
    :return: the latest version of geckodriver
    """
    url = requests.get('https://github.com/mozilla/geckodriver/releases/latest').url
    if '/tag/' not in url:
        return
    return url.split('/')[-1]

def get_dwnld_url_firefox(version):
    platform, architecture = get_platform_architecture_firefox()

    if platform == 'win':
        return 'https://github.com/mozilla/geckodriver/releases/download/' + version + '/geckodriver-' + version + '-' + platform + architecture + '.zip'
    else:
        return 'https://github.com/mozilla/geckodriver/releases/download/' + version + '/geckodriver-' + version + '-' + platform + architecture + '.tar.gz'
def get_major_version(version):
    """
    :param version: the version of chrome
    :return: the major version of chrome
    """
    return version.split('.')[0]

def get_chrome_driver_v(version):
    """
    :param version: the version of chrome
    :return: the chromedriver version needed
    """
    return requests.get('https://chromedriver.storage.googleapis.com/LATEST_RELEASE_' + str(version)).text

def get_chrome_driver_dwnld_url(version):
    """
    :param version: the version of webdriver
    :return: download url of webdriver
    """
    platform, architecture = get_platform_architecture_chrome()

    return 'https://chromedriver.storage.googleapis.com/' + str(version) + '/chromedriver_' + platform + str(architecture) + '.zip'

def dwnld_zip_file(url, save_path, chunk_size=128):

    print('Downloading...')

    r = requests.get(url)

    total_length = int(r.headers['Content-Length'])

    if total_length is None or total_length == 0:
        print('Download failed')
        exit()

    with ZipFile(BytesIO(r.content)) as my_zip_file:
        for chunk in progress.bar(r.iter_content(chunk_size=1024), expected_size=(total_length/1024) + 1):
            pass
        print('Download Successful')
        my_zip_file.extractall(save_path)

def dwnld_tar_file(url, save_path):

    print('Downloading...')

    response = requests.get(url)

    total_length = sum(len(chunk) for chunk in response.iter_content(8196))

    if total_length is None or total_length == 0:
        print('Download Failed')
        exit()

    with tarfile.open(fileobj=BytesIO(response.content), mode='r|gz') as my_tar_file:
        for chunk in progress.bar(response.iter_content(chunk_size=1024), expected_size=(total_length/1024) + 1):
            pass
        print('Download Successful')
        def is_within_directory(directory, target):
            
            abs_directory = os.path.abspath(directory)
            abs_target = os.path.abspath(target)
        
            prefix = os.path.commonprefix([abs_directory, abs_target])
            
            return prefix == abs_directory
        
        def safe_extract(tar, path=".", members=None, *, numeric_owner=False):
        
            for member in tar.getmembers():
                member_path = os.path.join(path, member.name)
                if not is_within_directory(path, member_path):
                    raise Exception("Attempted Path Traversal in Tar File")
        
            tar.extractall(path, members, numeric_owner=numeric_owner) 
            
        
        safe_extract(my_tar_file, save_path)

######## For Chrome ########

def setup_Chrome(version):
    mjVer = get_major_version(version)
    if mjVer != None:
        print('Installed version - ' + str(mjVer))
        chromeDv = get_chrome_driver_v(mjVer)
        print('Chrome Driver Version Needed -', chromeDv)
        dwnldLink = get_chrome_driver_dwnld_url(chromeDv)

        dwnld_zip_file(dwnldLink, './webdriver')
    else:
        print('Chrome is not downloaded')


######## For Firefox ########

def setup_Firefox(firefox_ver):
    arc_user = get_platform_architecture_firefox()
    # firefox_ver = get_firefox_version()
    if firefox_ver != None:
        print('Installed verision - ' + str(firefox_ver))
        latestDriverv = get_latest_geckodriver_version()
        print('Latest geckodriver version - ' + latestDriverv)
        dwnldLink = get_dwnld_url_firefox(latestDriverv)
        if dwnldLink.endswith('.tar.gz'):
            dwnld_tar_file(dwnldLink, './webdriver')
        else:
            pass
            dwnld_zip_file(dwnldLink, './webdriver')
    else:
        print('Firefox is not installed')
