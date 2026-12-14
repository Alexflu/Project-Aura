"""Build the PC-connected Android voice preview using an isolated local toolchain."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'artifacts/android-tools'
NO_WINDOW=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java-home',type=Path,default=TOOLS/'jdk')
    parser.add_argument('--sdk-root',type=Path,default=TOOLS/'sdk')
    parser.add_argument('--gradle',type=Path,default=TOOLS/'gradle/bin/gradle.bat')
    parser.add_argument('--prepare-model',action='store_true')
    args=parser.parse_args()
    java=args.java_home/'bin'/('java.exe' if os.name=='nt' else 'java')
    keytool=args.java_home/'bin'/('keytool.exe' if os.name=='nt' else 'keytool')
    if not java.is_file() or not args.gradle.is_file():
        raise RuntimeError('Provide JDK 17 and Gradle 8.13. See android/README.md. No global tools were changed.')
    if not (args.sdk_root/'platforms/android-35/android.jar').is_file():
        raise RuntimeError('The selected SDK needs Android 35 and build-tools 35.0.0.')
    lock=json.loads((ROOT/'android/model-lock.json').read_text())
    model=ROOT/'android/app/src/main/assets/wake-model.zip'
    if not model.is_file() and args.prepare_model:
        model.parent.mkdir(parents=True,exist_ok=True)
        temporary=model.with_suffix('.zip.part')
        subprocess.run(['curl.exe','--location','--fail','--show-error','--connect-timeout','15',
                        '--max-time','240','--output',str(temporary),lock['url']],check=True,creationflags=NO_WINDOW)
        if hashlib.sha256(temporary.read_bytes()).hexdigest()!=lock['sha256']:
            raise RuntimeError('The downloaded voice model did not match model-lock.json.')
        temporary.replace(model)
    if not model.is_file() or hashlib.sha256(model.read_bytes()).hexdigest()!=lock['sha256']:
        raise RuntimeError('Prepare the pinned offline model with --prepare-model before building.')
    env=os.environ.copy()
    env['JAVA_HOME']=str(args.java_home.resolve())
    env['ANDROID_HOME']=str(args.sdk_root.resolve())
    env['ANDROID_USER_HOME']=str(TOOLS/'android-user-home')
    env['GRADLE_USER_HOME']=str(TOOLS/'gradle-home')
    env['PATH']=str(java.parent)+os.pathsep+env.get('PATH','')
    sdk_property=args.sdk_root.resolve().as_posix().replace(':','\\:')
    (ROOT/'android/local.properties').write_text('sdk.dir='+sdk_property+'\n',encoding='utf-8',newline='\n')
    key=TOOLS/'debug.keystore'
    key.parent.mkdir(parents=True,exist_ok=True)
    if not key.is_file():
        subprocess.run([str(keytool),'-genkeypair','-noprompt','-keystore',str(key),'-storepass','android',
            '-keypass','android','-alias','auradebug','-keyalg','RSA','-keysize','2048','-validity','3650',
            '-dname','CN=Aura Development, O=Project Aura, C=US'],env=env,check=True,
            creationflags=NO_WINDOW,capture_output=True)
    output=ROOT/'artifacts/android';output.mkdir(parents=True,exist_ok=True)
    log=output/'build.log'
    with log.open('w') as capture:
        result=subprocess.run([str(args.gradle.resolve()),'--no-daemon','--console=plain',':app:assembleDebug',':app:lintDebug'],
            cwd=ROOT/'android',env=env,stdout=capture,stderr=subprocess.STDOUT,creationflags=NO_WINDOW)
    if result.returncode:
        print(log.read_text(errors='replace')[-12000:])
        raise RuntimeError('Android build/checks failed; see '+str(log))
    rtc=json.loads((ROOT/'android/webrtc-lock.json').read_text())
    rtc_version=rtc['coordinate'].rsplit(':',1)[1]
    archives=list((TOOLS/'gradle-home/caches/modules-2/files-2.1/io.github.webrtc-sdk/android'/rtc_version).glob('*/*.aar'))
    if len(archives)!=1 or hashlib.sha256(archives[0].read_bytes()).hexdigest()!=rtc['sha256']:
        raise RuntimeError('The resolved WebRTC archive did not match android/webrtc-lock.json.')
    version=re.search(r"versionName '([^']+)'",(ROOT/'android/app/build.gradle').read_text()).group(1)
    apk=output/f'ProjectAura-Android-{version}.apk'
    shutil.copy2(ROOT/'android/app/build/outputs/apk/debug/app-debug.apk',apk)
    digest=hashlib.sha256(apk.read_bytes()).hexdigest()
    apk.with_suffix('.apk.sha256').write_text(f'{digest}  {apk.name}\n')
    print(json.dumps(dict(apk=str(apk),sha256=digest,bytes=apk.stat().st_size,
        installed_on_phone=False,limits='Development-signed PC-connected preview. This build was not installed by the build script; locked-screen, interruption recovery and battery testing remain open.'),indent=2))


if __name__=='__main__':main()
