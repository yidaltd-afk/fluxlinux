package com.ivarna.fluxlinux.core.terminal

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.util.Log
import java.io.File
import java.util.UUID

/** Experiment only: one bounded, incremental host setup log per attempt. */
internal object HostInitLog {
    private const val TAG = "HostInitLog"
    private const val LIMIT = 256 * 1024
    private val active = ThreadLocal<Session>()
    private class Session(val ctx: Context, val file: File, val name: String) {
        var uri: Uri? = null
        var bytes = 0
        var lastPhase = ""
        var lastProgress = 0L
    }

    fun begin(ctx: Context) {
        if (ctx.packageName != "com.zenithblue.fluxlinux") return
        try {
            val name = "host-init-" + System.currentTimeMillis() + "-" +
                UUID.randomUUID().toString().take(8) + ".txt"
            val dir = File(ctx.filesDir, "host-init-logs").apply { mkdirs() }
            val s = Session(ctx.applicationContext, File(dir, name), name)
            active.set(s)
            if (Build.VERSION.SDK_INT >= 29) {
                try {
                    val values = ContentValues().apply {
                        put(MediaStore.MediaColumns.DISPLAY_NAME, name)
                        put(MediaStore.MediaColumns.MIME_TYPE, "text/plain")
                        put(MediaStore.MediaColumns.RELATIVE_PATH,
                            Environment.DIRECTORY_DOWNLOADS + "/FluxLinux-R4-Logs/")
                    }
                    s.uri = ctx.contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                } catch (e: Exception) {
                    Log.w(TAG, "Public log creation failed; keeping private log", e)
                }
            }
            note("BEGIN package=" + ctx.packageName + " sdk=" + Build.VERSION.SDK_INT +
                " free_bytes=" + ctx.filesDir.usableSpace + " public_uri=" + (s.uri != null))
        } catch (e: Exception) {
            Log.w(TAG, "Cannot start diagnostic log", e)
        }
    }

    fun location(): String {
        val s = active.get() ?: return "No diagnostic log"
        return if (s.uri != null) "Download/FluxLinux-R4-Logs/" + s.name
        else "Private log: " + s.name + " (public export failed)"
    }

    fun progress(done: Long, total: Long, phase: String) {
        val s = active.get() ?: return
        val now = android.os.SystemClock.elapsedRealtime()
        if (phase != s.lastPhase || now - s.lastProgress >= 3000 || (total > 0 && done >= total)) {
            s.lastPhase = phase
            s.lastProgress = now
            note("PROGRESS " + phase + " " + done + "/" + total)
        }
    }

    fun note(message: String, error: Throwable? = null) {
        val s = active.get() ?: return
        val text = java.time.Instant.now().toString() + " " + message.take(4096) +
            (error?.let { "\n" + Log.getStackTraceString(it).take(8192) } ?: "") + "\n"
        val data = text.toByteArray(Charsets.UTF_8)
        if (s.bytes + data.size > LIMIT) return
        s.bytes += data.size
        try { s.file.appendBytes(data) } catch (e: Exception) { Log.w(TAG, "Private log write failed", e) }
        val uri = s.uri ?: return
        try {
            val stream = s.ctx.contentResolver.openOutputStream(uri, "wa")
                ?: throw java.io.IOException("No output stream")
            stream.use { it.write(data); it.flush() }
        } catch (e: Exception) {
            s.uri = null
            Log.w(TAG, "Public log append failed; keeping private log", e)
        }
    }

    fun end() { active.remove() }
}
