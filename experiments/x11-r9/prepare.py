from pathlib import Path
import re
def edit(name,old,new):
 p=Path(name);s=p.read_text()
 assert s.count(old)==1,(name,old,s.count(old))
 p.write_text(s.replace(old,new))
# Independent test application, normal Android debug signing, not stock signer.
p=Path("lorie-app/build.gradle");s=p.read_text()
assert s.count('applicationId "com.termux.x11"')==1
s=s.replace('applicationId "com.termux.x11"','applicationId "org.geni.x11"')
s,n=re.subn(r'(?ms)^    signingConfigs\.debug \{\n.*?^    \}\n','',s)
assert n==1
# Use the same fresh independent debug keystore that the workflow creates.
assert s.count("android {\n")==1
s=s.replace("android {\n", "android {\n    signingConfigs.debug.storeFile = file(System.getProperty(\"user.home\") + \"/.android/debug.keystore\")\n", 1)
p.write_text(s)
edit("shell-loader/build.gradle",'ext.targetApplicationId = "com.termux.x11"','ext.targetApplicationId = "org.geni.x11"')
edit("lorie/src/main/res/values/strings.xml",'<!ENTITY TERMUX_X11_APP_NAME "Termux:X11">','<!ENTITY TERMUX_X11_APP_NAME "geni X11 R9">')
edit("lorie/src/main/cpp/lorie/lorie.h","#define PORT 7892","#define PORT 17892")
edit("lorie/src/main/cpp/lorie/lorie.h","#define DOCUMENT_PORT_BASE 7900","#define DOCUMENT_PORT_BASE 17900")
edit("lorie/src/main/AndroidManifest.xml",'android:taskAffinity=".MainActivity"','android:taskAffinity="org.geni.x11.MainActivity"')
edit("lorie/src/main/AndroidManifest.xml",'android:taskAffinity=".LoriePreferences"','android:taskAffinity="org.geni.x11.LoriePreferences"')
# Keep Java/JNI namespaces, isolate only external broadcast action names.
for p in list(Path("lorie/src").rglob("*.java"))+[Path("lorie/src/main/AndroidManifest.xml")]:
 s=p.read_text()
 t=re.sub(r'(?<=")com\.termux\.x11\.(?:CmdEntryPoint\.ACTION_START|ACTION_STOP|ACTION_PREFERENCES_CHANGED|ACTION_CUSTOM|CHANGE_PREFERENCE)(?=")',lambda m:m.group().replace("com.termux.x11","org.geni.x11",1),s)
 if t!=s:p.write_text(t)
# Independent companion package: no overwrite of installed Termux:X11 files.
p=Path("shell-loader/companion-package.gradle");s=p.read_text()
s=s.replace("def pkgName = 'termux-x11-nightly'","def pkgName = 'geni-x11-r9'")
s=s.replace("rename { it - '.in' }","rename { (it - '.in').replace('termux-x11', 'geni-x11') }")
s=s.replace("['termux-x11', 'termux-x11-preference']","['geni-x11', 'geni-x11-preference']")
s=s.replace("libexec/termux-x11","libexec/geni-x11")
s=s.replace("replaces = termux-x11\nconflict = termux-x11\nprovides = termux-x11\n","")
assert "def pkgName = 'geni-x11-r9'" in s and "['geni-x11', 'geni-x11-preference']" in s and "libexec/termux-x11" not in s
p.write_text(s)
for p in Path("shell-loader/scripts").glob("*.in"):
 s=p.read_text().replace("libexec/termux-x11","libexec/geni-x11").replace('nice-name="termux-x11 ','nice-name="geni-x11 ').replace("com.termux.x11.CHANGE_PREFERENCE","org.geni.x11.CHANGE_PREFERENCE")
 p.write_text(s)
