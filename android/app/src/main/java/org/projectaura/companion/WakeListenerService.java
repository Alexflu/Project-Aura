package org.projectaura.companion;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.AudioRecordingConfiguration;
import android.media.MediaRecorder;
import android.media.ToneGenerator;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import org.json.JSONArray;
import org.json.JSONObject;
import org.vosk.Model;
import org.vosk.Recognizer;
import java.io.File;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

public final class WakeListenerService extends Service {
    private static final String CHANNEL = "aura-listening";
    private static final int NOTICE = 1;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final AtomicBoolean running = new AtomicBoolean(false);
    private final WakeGate gate = new WakeGate();
    private volatile AudioRecord recorder;
    private volatile boolean silenced;
    private TextToSpeech speech;
    private boolean offlineSpeech;
    private PowerManager.WakeLock wakeLock;
    private SharedPreferences prefs;
    public static volatile boolean isAlive;
    public static volatile float micLevel;
    public static volatile boolean calling;
    public static volatile String lastTranscript="";
    private final Object callMonitor=new Object();
    private final AtomicInteger callGeneration=new AtomicInteger();
    private PhoneVoiceClient voiceClient;
    private AudioManager.AudioRecordingCallback recordingCallback;
    private ToneGenerator wakeTone;

    @Override public void onCreate() {
        super.onCreate();
        prefs = getSharedPreferences("aura", MODE_PRIVATE);
        NotificationManager notifications = getSystemService(NotificationManager.class);
        notifications.createNotificationChannel(new NotificationChannel(CHANNEL, "Aura listening", NotificationManager.IMPORTANCE_LOW));
        wakeLock = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ProjectAura:WakeListener");
        wakeLock.setReferenceCounted(false);
        speech = new TextToSpeech(this, result -> main.post(() -> {
            if (result != TextToSpeech.SUCCESS || speech == null) return;
            speech.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
            if (speech.getVoices() != null) for (Voice voice : speech.getVoices()) {
                if (!voice.isNetworkConnectionRequired() && "en".equals(voice.getLocale().getLanguage())) {
                    offlineSpeech = speech.setVoice(voice) == TextToSpeech.SUCCESS;
                    if (offlineSpeech) break;
                }
            }
        }));
    }

    private Notification notification(String text) {
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        PendingIntent stop = PendingIntent.getService(this, 1,
                new Intent(this, WakeListenerService.class).setAction("STOP"),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder builder=new Notification.Builder(this, CHANNEL).setSmallIcon(R.drawable.ic_voice)
                .setContentTitle("Project Aura").setContentText(text).setContentIntent(open)
                .setOngoing(true).setOnlyAlertOnce(true)
                .addAction(new Notification.Action.Builder(null, "Stop listening", stop).build());
        if(calling){
            PendingIntent end=PendingIntent.getService(this,2,new Intent(this,WakeListenerService.class).setAction("END_CALL"),
                    PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
            builder.addAction(new Notification.Action.Builder(null,"End call",end).build());
        }
        return builder.build();
    }

    private void status(String text) {
        if (!running.get()) return;
        prefs.edit().putString("status", text).apply();
        getSystemService(NotificationManager.class).notify(NOTICE, notification(text));
    }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && "STOP".equals(intent.getAction())) { stopSelf(); return START_NOT_STICKY; }
        if(intent!=null&&"END_CALL".equals(intent.getAction())){endPhoneCall();return START_NOT_STICKY;}
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            stopSelf(); return START_NOT_STICKY;
        }
        if (running.compareAndSet(false, true)) {
            isAlive = true;
            prefs.edit().putString("error", "").apply();
            startForeground(NOTICE, notification("Preparing local voice…"),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE | ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
            status("Preparing local voice…");
            worker.execute(this::listen);
        }
        // A background restart must not claim microphone access it no longer has.
        return START_NOT_STICKY;
    }

    private void listen() {
        AudioRecord audio = null;
        try {
            File files = ModelFiles.prepare(this);
            if (!running.get()) return;
            try (Model model = new Model(files.getAbsolutePath());
                 Recognizer recognizer = new Recognizer(model, 16000f,
                         "[\"hey aura\", \"okay aura\", \"hello aura\", \"[unk]\"]")) {
                recognizer.setWords(true);
                audio=openRecorder();
                synchronized(wakeLock){if(running.get())wakeLock.acquire(35 * 60 * 1000L);}
                status("Listening for Hey Aura");
                byte[] buffer = new byte[2560];
                long suppressUntil = 0;
                long renewAt = SystemClock.elapsedRealtime() + 30 * 60 * 1000L;
                boolean suppressed = false;
                while (running.get()) {
                    int count = audio.read(buffer, 0, buffer.length, AudioRecord.READ_BLOCKING);
                    if (!running.get()) break;
                    if (count < 0) throw new IllegalStateException("Microphone stopped. Open Aura to try again.");
                    if (count == 0) continue;
                    long now = SystemClock.elapsedRealtime();
                    if (now >= renewAt) { synchronized(wakeLock){if(running.get())wakeLock.acquire(35 * 60 * 1000L);} renewAt = now + 30 * 60 * 1000L; }
                    micLevel = silenced ? 0 : WakeGate.inputLevel(buffer, count);
                    AudioManager manager = getSystemService(AudioManager.class);
                    boolean phoneCall = manager.getMode() == AudioManager.MODE_IN_CALL || manager.getMode() == AudioManager.MODE_IN_COMMUNICATION;
                    if (silenced || phoneCall || now < suppressUntil) { suppressed = true; continue; }
                    if (suppressed) { recognizer.reset(); suppressed = false; }
                    if (recognizer.acceptWaveForm(buffer, count)) {
                        JSONObject result = new JSONObject(recognizer.getResult());
                        JSONArray words = result.optJSONArray("result");
                        double confidence = 0;
                        if (words != null && words.length() > 0) {
                            for (int i = 0; i < words.length(); i++) confidence += words.getJSONObject(i).optDouble("conf", 0);
                            confidence /= words.length();
                        }
                        if (gate.accept(result.optString("text", ""), confidence, now)) {
                            prefs.edit().putString("last_heard", new SimpleDateFormat("h:mm a", Locale.getDefault()).format(new Date())).apply();
                            PhoneConnection paired=PhoneConnection.load(this);
                            if(paired!=null){
                                calling=true;
                                closeRecorder(audio);audio=null;micLevel=0;
                                int generation=callGeneration.incrementAndGet();
                                main.post(()->startPhoneCall(paired,generation));
                                synchronized(callMonitor){
                                    while(running.get()&&calling){
                                        callMonitor.wait(1000);
                                        if(SystemClock.elapsedRealtime()>=renewAt){
                                            synchronized(wakeLock){if(running.get())wakeLock.acquire(35*60*1000L);}
                                            renewAt=SystemClock.elapsedRealtime()+30*60*1000L;
                                        }
                                    }
                                }
                                if(!running.get())break;
                                audio=openRecorder();recognizer.reset();
                                suppressUntil=SystemClock.elapsedRealtime()+1000;
                                status("Listening for Hey Aura");
                            }else{
                                suppressUntil=now+4500;
                                main.post(this::reply);
                            }
                        }
                        recognizer.reset();
                    }
                }
            }
        } catch (Exception error) {
            if (running.get()) {
                prefs.edit().putString("error", "Listening stopped: " + error.getMessage()).apply();
                main.post(this::stopSelf);
            }
        } finally {
            micLevel = 0;
            closeRecorder(audio);
            releaseWakeLock();
        }
    }

    private AudioRecord openRecorder() throws Exception {
        if(!running.get())throw new InterruptedException("Listening stopped");
        int minimum=AudioRecord.getMinBufferSize(16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT);
        if(minimum<=0)throw new IllegalStateException("This phone cannot open the local microphone format.");
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED)
            throw new SecurityException("Allow microphone access before starting Aura.");
        AudioRecord current=new AudioRecord.Builder().setAudioSource(MediaRecorder.AudioSource.VOICE_RECOGNITION)
                .setAudioFormat(new AudioFormat.Builder().setSampleRate(16000).setChannelMask(AudioFormat.CHANNEL_IN_MONO)
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
                .setBufferSizeInBytes(Math.max(minimum,8000)).build();
        try {
            if(!running.get())throw new InterruptedException("Listening stopped");
            recorder=current;
            recordingCallback=new AudioManager.AudioRecordingCallback(){
                @Override public void onRecordingConfigChanged(java.util.List<AudioRecordingConfiguration> configurations){
                    if(!running.get()||recorder!=current||calling)return;
                    synchronized(current){
                        if(recorder!=current)return;
                        AudioRecordingConfiguration config=current.getActiveRecordingConfiguration();
                        silenced=config!=null&&config.isClientSilenced();
                    }
                    if(silenced)micLevel=0;
                    status(silenced?"Microphone is busy":"Listening for Hey Aura");
                }
            };
            current.registerAudioRecordingCallback(getMainExecutor(),recordingCallback);
            current.startRecording();
            return current;
        }catch(Exception error){closeRecorder(current);throw error;}
    }

    private void closeRecorder(AudioRecord current){
        if(current==null)return;
        synchronized(current){
            if(recorder==current)recorder=null;
            if(recordingCallback!=null){
                current.unregisterAudioRecordingCallback(recordingCallback);recordingCallback=null;
            }
            try{current.stop();}catch(IllegalStateException ignored){}
            current.release();
        }
        silenced=false;
    }

    private void releaseWakeLock(){
        if(wakeLock!=null)synchronized(wakeLock){if(wakeLock.isHeld())wakeLock.release();}
    }

    private void startPhoneCall(PhoneConnection paired,int generation){
        if(!running.get()||!calling||generation!=callGeneration.get())return;
        // The local cue still helps find the phone when the paired PC is offline.
        wakeTone=new ToneGenerator(AudioManager.STREAM_MUSIC,70);
        wakeTone.startTone(ToneGenerator.TONE_PROP_BEEP,140);
        main.postDelayed(()->{if(wakeTone!=null){wakeTone.release();wakeTone=null;}},500);
        lastTranscript="";
        voiceClient=new PhoneVoiceClient(this,paired,new PhoneVoiceClient.Listener(){
            @Override public void status(String text){if(generation==callGeneration.get())WakeListenerService.this.status(text);}
            @Override public void input(float value){if(running.get()&&generation==callGeneration.get())micLevel=value;}
            @Override public void transcript(String text){if(generation==callGeneration.get())lastTranscript=text;}
            @Override public void finished(String reason,boolean stopListening){
                if(generation!=callGeneration.get())return;
                if(stopListening)running.set(false);
                voiceClient=null;calling=false;micLevel=0;
                prefs.edit().putString("last_call",reason).apply();
                synchronized(callMonitor){callMonitor.notifyAll();}
                WakeListenerService.this.status("Listening for Hey Aura");
                if(stopListening)stopSelf();
            }
        });
        voiceClient.start();
    }

    private void endPhoneCall(){
        if(voiceClient!=null)voiceClient.finish("Call ended on phone");
        callGeneration.incrementAndGet();calling=false;
        synchronized(callMonitor){callMonitor.notifyAll();}
    }

    private void reply() {
        if (!running.get()) return;
        status("I'm here");
        boolean spoken = offlineSpeech && speech != null && speech.speak("I'm over here!", TextToSpeech.QUEUE_FLUSH, null, "aura-finder") == TextToSpeech.SUCCESS;
        if (!spoken) {
            ToneGenerator tone = new ToneGenerator(AudioManager.STREAM_MUSIC, 80);
            tone.startTone(ToneGenerator.TONE_PROP_ACK, 450);
            main.postDelayed(tone::release, 800);
        }
        main.postDelayed(() -> status("Listening for Hey Aura"), 4500);
    }

    @Override public void onDestroy() {
        running.set(false);
        endPhoneCall();
        gate.setEnabled(false);
        isAlive = false;
        micLevel = 0;
        main.removeCallbacksAndMessages(null);
        if(wakeTone!=null){wakeTone.release();wakeTone=null;}
        AudioRecord active = recorder;
        if (active != null) { synchronized(active){try { active.stop(); } catch (IllegalStateException ignored) {}} }
        worker.shutdownNow();
        if (speech != null) { speech.stop(); speech.shutdown(); speech = null; }
        releaseWakeLock();
        prefs.edit().putString("status", "Not listening").apply();
        stopForeground(STOP_FOREGROUND_REMOVE);
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent intent) { return null; }
}
