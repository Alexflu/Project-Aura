package org.projectaura.companion;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

final class ModelFiles {
    private ModelFiles() {}
    static File prepare(Context context) throws IOException {
        File root = new File(context.getFilesDir(), "wake-model-0.15");
        File ready = new File(root, ".ready");
        if (ready.isFile() && new File(root, "am/final.mdl").isFile()) return root;
        if (!root.isDirectory() && !root.mkdirs()) throw new IOException("Not enough space to prepare the local voice model.");
        String prefix = root.getCanonicalPath() + File.separator;
        long total = 0;
        int entries = 0;
        byte[] buffer = new byte[65536];
        try (ZipInputStream zip = new ZipInputStream(context.getAssets().open("wake-model.zip"))) {
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                if (Thread.currentThread().isInterrupted()) throw new IOException("Setup stopped.");
                if (++entries > 256) throw new IOException("Invalid voice model archive.");
                String name = entry.getName();
                int slash = name.indexOf('/');
                if (slash < 0 || slash == name.length() - 1) continue;
                name = name.substring(slash + 1);
                File target = new File(root, name);
                if (!target.getCanonicalPath().startsWith(prefix)) throw new IOException("Invalid voice model path.");
                if (entry.isDirectory()) {
                    if (!target.isDirectory() && !target.mkdirs()) throw new IOException("Cannot prepare local voice files.");
                } else {
                    File parent = target.getParentFile();
                    if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("Cannot prepare local voice files.");
                    try (FileOutputStream output = new FileOutputStream(target)) {
                        int count;
                        while ((count = zip.read(buffer)) != -1) {
                            total += count;
                            if (total > 160L * 1024 * 1024) throw new IOException("Voice model is too large.");
                            output.write(buffer, 0, count);
                        }
                    }
                }
            }
        }
        if (!new File(root, "am/final.mdl").isFile() || !new File(root, "conf/model.conf").isFile())
            throw new IOException("The local voice model is incomplete.");
        if (!ready.createNewFile() && !ready.isFile()) throw new IOException("Cannot save voice setup.");
        return root;
    }
}
