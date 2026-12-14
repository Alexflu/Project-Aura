package org.projectaura.companion;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.AudioFocusRequest;
import android.media.MediaRecorder;
import android.media.ToneGenerator;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import org.json.JSONObject;
import org.webrtc.*;
import org.webrtc.audio.JavaAudioDeviceModule;
import java.util.Collections;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/** One native audio session. No HTTP polling, peer or audio capture survives finish(). */
public final class PhoneVoiceClient {
    public interface Listener {
        void status(String text);
        void input(float level);
        void transcript(String text);
        void finished(String reason,boolean stopListening);
    }
    private final Context context;
    private final PhoneConnection connection;
    private final Listener listener;
    private final Handler main=new Handler(Looper.getMainLooper());
    private final ScheduledExecutorService network=Executors.newScheduledThreadPool(2);
    private final AtomicBoolean closed=new AtomicBoolean(),offered=new AtomicBoolean(),polling=new AtomicBoolean();
    private final String requestId=UUID.randomUUID().toString();
    private volatile String callId;
    private volatile boolean connected;
    private boolean stopListening;
    private volatile long playedAt;
    private PeerConnectionFactory factory;
    private JavaAudioDeviceModule audio;
    private PeerConnection peer;
    private AudioSource source;
    private AudioTrack track;
    private DataChannel channel;
    private PhoneRpc rpc;
    private AudioManager manager;
    private AudioFocusRequest focus;
    private boolean focused;
    private ToneGenerator readyTone;
    private final Runnable setupDeadline=()->finish("Voice setup timed out. Listening locally again.");

    public PhoneVoiceClient(Context context,PhoneConnection connection,Listener listener) {
        this.context=context.getApplicationContext();this.connection=connection;this.listener=listener;
    }

    public void start() {
        if(closed.get())return;
        listener.status("Checking Aura's conversation on "+connection.pcName+"…");
        network.execute(this::prepare);
    }

    private void prepare() {
        if(closed.get())return;
        try {
            if(rpc==null)rpc=new PhoneRpc(connection.endpoint,connection.pin,connection.credential);
            JSONObject state=rpc.post("/v1/calls/prepare",new JSONObject().put("request_id",requestId));
            if(closed.get())return;
            if(!state.optBoolean("ready",false)){
                main.post(()->{if(!closed.get())listener.status(state.optString("status","Waiting for Aura to finish on the PC…"));});
                network.schedule(this::prepare,1,TimeUnit.SECONDS);
                return;
            }
            main.post(this::startAudio);
        }catch(Exception error){main.post(()->finish("Couldn't resume Aura's conversation: "+error.getMessage()));}
    }

    private void startAudio() {
        if(closed.get())return;
        listener.status("Connecting to Aura on "+connection.pcName+"…");
        main.postDelayed(setupDeadline,60000);
        try {
            manager=context.getSystemService(AudioManager.class);
            int mode=manager.getMode();
            if(mode==AudioManager.MODE_IN_CALL||mode==AudioManager.MODE_IN_COMMUNICATION)
                throw new IllegalStateException("Another phone call is using audio.");
            AudioAttributes attributes=new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
            focus=new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(attributes)
                    .setOnAudioFocusChangeListener(change->{
                        if(change==AudioManager.AUDIOFOCUS_LOSS||change==AudioManager.AUDIOFOCUS_LOSS_TRANSIENT)
                            main.post(()->finish("Another call or app needs the phone audio."));
                    },main).build();
            focused=manager.requestAudioFocus(focus)==AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
            if(!focused)throw new IllegalStateException("Another app is using phone audio.");
            PeerConnectionFactory.initialize(PeerConnectionFactory.InitializationOptions.builder(context).createInitializationOptions());
            audio=JavaAudioDeviceModule.builder(context).setEnableVolumeLogger(false)
                .setAudioSource(MediaRecorder.AudioSource.VOICE_RECOGNITION).setAudioAttributes(attributes)
                .setAudioFormat(android.media.AudioFormat.ENCODING_PCM_16BIT)
                .setUseHardwareAcousticEchoCanceler(false).setUseHardwareNoiseSuppressor(false)
                .setAudioRecordErrorCallback(new JavaAudioDeviceModule.AudioRecordErrorCallback(){
                    @Override public void onWebRtcAudioRecordInitError(String message){audioFailed();}
                    @Override public void onWebRtcAudioRecordStartError(JavaAudioDeviceModule.AudioRecordStartErrorCode code,String message){audioFailed();}
                    @Override public void onWebRtcAudioRecordError(String message){audioFailed();}
                })
                .setAudioTrackErrorCallback(new JavaAudioDeviceModule.AudioTrackErrorCallback(){
                    @Override public void onWebRtcAudioTrackInitError(String message){audioFailed();}
                    @Override public void onWebRtcAudioTrackStartError(JavaAudioDeviceModule.AudioTrackStartErrorCode code,String message){audioFailed();}
                    @Override public void onWebRtcAudioTrackError(String message){audioFailed();}
                })
                .setSamplesReadyCallback(samples->{
                    if(!closed.get())listener.input(WakeGate.inputLevel(samples.getData(),samples.getData().length));
                })
                .setPlaybackSamplesReadyCallback(samples->{
                    if(!closed.get()&&WakeGate.inputLevel(samples.getData(),samples.getData().length)>.003f)
                        playedAt=SystemClock.elapsedRealtime();
                }).createAudioDeviceModule();
            factory=PeerConnectionFactory.builder().setAudioDeviceModule(audio).createPeerConnectionFactory();
            PeerConnection.RTCConfiguration config=new PeerConnection.RTCConfiguration(Collections.emptyList());
            config.sdpSemantics=PeerConnection.SdpSemantics.UNIFIED_PLAN;
            peer=factory.createPeerConnection(config,new Observer());
            if(peer==null)throw new IllegalStateException("The phone could not prepare voice audio.");
            MediaConstraints constraints=new MediaConstraints();
            constraints.optional.add(new MediaConstraints.KeyValuePair("googEchoCancellation","true"));
            constraints.optional.add(new MediaConstraints.KeyValuePair("googNoiseSuppression","true"));
            source=factory.createAudioSource(constraints);
            track=factory.createAudioTrack("aura-phone-input",source);
            peer.addTrack(track,Collections.singletonList("aura-phone"));
            channel=peer.createDataChannel("oai-events",new DataChannel.Init());
            peer.createOffer(new Sdp() {
                @Override public void onCreateSuccess(SessionDescription offer) { main.post(()->{
                    if(closed.get())return;
                    peer.setLocalDescription(new Sdp(){
                        @Override public void onSetSuccess(){main.postDelayed(PhoneVoiceClient.this::sendOffer,2000);}
                    },offer);
                });}
            },new MediaConstraints());
        } catch(Exception|LinkageError error) { finish("Phone audio could not start: "+error.getMessage()); }
    }

    private void audioFailed(){main.post(()->finish("Phone audio stopped. Listening locally again."));}

    private class Sdp implements SdpObserver {
        @Override public void onCreateSuccess(SessionDescription value) {}
        @Override public void onSetSuccess() {}
        @Override public void onCreateFailure(String error){main.post(()->finish("Phone audio could not connect."));}
        @Override public void onSetFailure(String error){main.post(()->finish("Phone audio could not connect."));}
    }

    private class Observer implements PeerConnection.Observer {
        @Override public void onConnectionChange(PeerConnection.PeerConnectionState state){main.post(()->{
            if(closed.get())return;
            if(state==PeerConnection.PeerConnectionState.CONNECTED){
                if(!connected){
                    readyTone=new ToneGenerator(AudioManager.STREAM_MUSIC,70);
                    readyTone.startTone(ToneGenerator.TONE_PROP_ACK,180);
                    main.postDelayed(()->{if(readyTone!=null){readyTone.release();readyTone=null;}},500);
                }
                connected=true;listener.status("Connected · Aura is listening");
            }
            else if(state==PeerConnection.PeerConnectionState.FAILED||state==PeerConnection.PeerConnectionState.DISCONNECTED)
                finish("Voice connection ended. Listening locally again.");
        });}
        @Override public void onIceGatheringChange(PeerConnection.IceGatheringState state){
            if(state==PeerConnection.IceGatheringState.COMPLETE)main.post(PhoneVoiceClient.this::sendOffer);
        }
        @Override public void onSignalingChange(PeerConnection.SignalingState state){}
        @Override public void onIceConnectionChange(PeerConnection.IceConnectionState state){}
        @Override public void onIceConnectionReceivingChange(boolean receiving){}
        @Override public void onIceCandidate(IceCandidate candidate){}
        @Override public void onIceCandidatesRemoved(IceCandidate[] candidates){}
        @Override public void onAddStream(MediaStream stream){}
        @Override public void onRemoveStream(MediaStream stream){}
        @Override public void onDataChannel(DataChannel value){}
        @Override public void onRenegotiationNeeded(){}
        @Override public void onAddTrack(RtpReceiver receiver,MediaStream[] streams){
            main.post(()->{if(!closed.get()&&receiver.track() instanceof AudioTrack)((AudioTrack)receiver.track()).setVolume(1);});
        }
    }

    private void sendOffer() {
        if(closed.get()||peer==null||peer.getLocalDescription()==null||!offered.compareAndSet(false,true))return;
        final String offer=peer.getLocalDescription().description;
        network.execute(()->connectOffer(offer));
    }

    private void connectOffer(String offer) {
            try {
                if(closed.get())return;
                JSONObject ready=rpc.post("/v1/calls/prepare",new JSONObject().put("request_id",requestId));
                if(!ready.optBoolean("ready",false)){waitForReply(offer,ready);return;}
                main.post(()->{if(!closed.get()){
                    main.removeCallbacks(setupDeadline);main.postDelayed(setupDeadline,60000);
                    listener.status("Connecting to Aura on "+connection.pcName+"…");
                }});
                JSONObject result=rpc.post("/v1/calls/start",new JSONObject().put("request_id",requestId).put("sdp",offer));
                if(result.has("ready")&&!result.optBoolean("ready")){waitForReply(offer,result);return;}
                callId=result.getString("call_id");
                String answer=result.getString("sdp");
                main.post(()->{
                    if(closed.get())return;
                    peer.setRemoteDescription(new Sdp(){
                        @Override public void onSetSuccess(){main.post(()->{
                            if(closed.get())return;
                            main.removeCallbacks(setupDeadline);
                            main.postDelayed(()->{if(!connected)finish("Phone audio did not connect.");},10000);
                            network.scheduleWithFixedDelay(PhoneVoiceClient.this::poll,0,1,TimeUnit.SECONDS);
                        });}
                    },new SessionDescription(SessionDescription.Type.ANSWER,answer));
                });
            } catch(Exception error){main.post(()->finish("Couldn't connect to Aura: "+error.getMessage()));}
    }

    private void waitForReply(String offer,JSONObject state){
        if(closed.get())return;
        main.post(()->{if(!closed.get()){
            main.removeCallbacks(setupDeadline);
            listener.status(state.optString("status","Waiting for Aura to finish on the PC…"));
        }});
        network.schedule(()->connectOffer(offer),1,TimeUnit.SECONDS);
    }

    private void poll() {
        if(closed.get()||!polling.compareAndSet(false,true))return;
        try {
            JSONObject data=new JSONObject().put("request_id",requestId).put("call_id",callId)
                    .put("connected",connected).put("playing",SystemClock.elapsedRealtime()-playedAt<500);
            JSONObject state=rpc.post("/v1/calls/status",data);
            main.post(()->{
                if(closed.get())return;
                if("standby".equals(state.optString("phase"))){
                    stopListening=state.optBoolean("stop_listening");
                    finish(state.optString("reason","Call ended"));return;
                }
                if(connected)listener.status(state.optBoolean("keep_open")?"Connected · Keeping this call open":"Connected · Aura is listening");
                org.json.JSONArray messages=state.optJSONArray("messages");
                if(messages!=null){
                    StringBuilder text=new StringBuilder();
                    for(int i=0;i<messages.length();i++){
                        JSONObject item=messages.optJSONObject(i);if(item==null)continue;
                        text.append("user".equals(item.optString("role"))?"You: ":"Aura: ")
                            .append(item.optString("text")).append("\n\n");
                    }
                    listener.transcript(text.toString().trim());
                }
            });
        } catch(Exception error){main.post(()->finish("PC connection lost. Listening locally again."));}
        finally {polling.set(false);}
    }

    public void finish(String reason) {
        if(Looper.myLooper()!=Looper.getMainLooper()){main.post(()->finish(reason));return;}
        if(!closed.compareAndSet(false,true))return;
        main.removeCallbacksAndMessages(null);
        if(readyTone!=null){readyTone.release();readyTone=null;}
        connected=false;
        // Stop local capture/playback before waiting for any PC acknowledgment.
        if(track!=null)track.setEnabled(false);
        if(channel!=null){channel.close();channel.dispose();channel=null;}
        if(peer!=null){peer.close();peer.dispose();peer=null;}
        if(track!=null){track.dispose();track=null;}
        if(source!=null){source.dispose();source=null;}
        if(factory!=null){factory.dispose();factory=null;}
        if(audio!=null){audio.release();audio=null;}
        if(focused){manager.abandonAudioFocusRequest(focus);focused=false;}
        listener.input(0);
        network.execute(()->{
            try {
                PhoneRpc stop=new PhoneRpc(connection.endpoint,connection.pin,connection.credential);
                JSONObject data=new JSONObject().put("request_id",requestId);
                if(callId!=null)data.put("call_id",callId);
                stop.post("/v1/calls/stop",data);
            } catch(Exception ignored){ /* The PC's missing-heartbeat guard also closes the session. */ }
        });
        network.shutdown();
        listener.finished(reason,stopListening);
    }
}
