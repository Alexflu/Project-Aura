package org.projectaura.companion;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.widget.Button;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.EditText;
import android.widget.Toast;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private TextView status, lastHeard, detail, transcript;
    private Button listen, pair, end;
    private PhoneConnection connection;
    private final ExecutorService network=Executors.newSingleThreadExecutor();
    private ProgressBar level;
    private boolean visible;
    private final Runnable refresh = new Runnable() {
        @Override public void run() {
            if (!visible) return;
            SharedPreferences prefs = getSharedPreferences("aura", MODE_PRIVATE);
            boolean active = WakeListenerService.isAlive;
            status.setText(active ? prefs.getString("status", "Starting…") : "Not listening");
            listen.setText(active ? "Stop listening" : "Start listening");
            level.setProgress(active ? Math.min(100, (int)(WakeListenerService.micLevel * 400)) : 0);
            String last = prefs.getString("last_heard", "");
            lastHeard.setText(last.isEmpty() ? "" : "Last heard you at " + last);
            String error = prefs.getString("error", "");
            String info=connection==null?"Pair with Aura on your PC for conversations. The offline finder reply works without pairing.":
                    "Paired with "+connection.pcName+". Keep the PC on and use the same network. Calls close after inactivity unless you ask Aura to keep one open.";
            String lastCall=prefs.getString("last_call","");
            detail.setText(!active&&!error.isEmpty()?error:info+(lastCall.isEmpty()?"":"\n\n"+lastCall));
            end.setVisibility(WakeListenerService.calling?android.view.View.VISIBLE:android.view.View.GONE);
            pair.setEnabled(!WakeListenerService.calling);
            pair.setText(connection==null?"Pair with PC":"PC connection");
            transcript.setText(WakeListenerService.lastTranscript);
            handler.postDelayed(this, 300);
        }
    };

    @Override public void onCreate(Bundle savedState) {
        super.onCreate(savedState);
        setContentView(R.layout.activity_main);
        status = findViewById(R.id.status);
        lastHeard = findViewById(R.id.last_heard);
        detail = findViewById(R.id.detail);
        listen = findViewById(R.id.listen);
        level = findViewById(R.id.input_level);
        pair=findViewById(R.id.pair_pc);end=findViewById(R.id.end_call);transcript=findViewById(R.id.transcript);
        connection=PhoneConnection.load(this);
        pair.setOnClickListener(view->showPairDialog(null));
        end.setOnClickListener(view->startService(new Intent(this,WakeListenerService.class).setAction("END_CALL")));
        listen.setOnClickListener(view -> {
            if (WakeListenerService.isAlive) stopService(new Intent(this, WakeListenerService.class));
            else requestListening();
        });
        if(getIntent().getData()!=null)showPairDialog(getIntent().getDataString());
    }

    @Override protected void onNewIntent(Intent intent){super.onNewIntent(intent);setIntent(intent);showPairDialog(intent.getDataString());}

    private void showPairDialog(String link){
        EditText input=new EditText(this);
        input.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        input.setImeOptions(android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        input.setHint("Paste the pairing link from Aura");input.setSingleLine(true);
        if(link!=null)input.setText(link);
        AlertDialog.Builder builder=new AlertDialog.Builder(this).setTitle("Connect to Aura on your PC")
                .setMessage("In Aura’s Companion controls, choose Pair phone. Use its link here while both devices are on the same network.")
                .setView(input).setPositiveButton("Pair",null).setNegativeButton("Cancel",null);
        if(connection!=null)builder.setNeutralButton("Forget PC",(dialog,which)->{
            PhoneConnection old=connection;
            stopService(new Intent(this,WakeListenerService.class));
            PhoneConnection.forget(this);connection=null;
            network.execute(()->{try{new PhoneRpc(old.endpoint,old.pin,old.credential).post("/v1/unpair",new JSONObject());}catch(Exception ignored){}});
        });
        AlertDialog dialog=builder.create();dialog.setOnShowListener(ignored->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{
            final PairingAddress address;
            try{address=PairingAddress.parse(input.getText().toString());}
            catch(Exception error){input.setError(error.getMessage());return;}
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);
            network.execute(()->{
                try{
                    JSONObject result=new PhoneRpc(address.endpoint,address.pin,null).post("/v1/pair",
                            new JSONObject().put("code",address.code).put("label",Build.MODEL));
                    PhoneConnection saved=new PhoneConnection(address.endpoint,address.pin,result.getString("credential"),result.optString("pc_name","your PC"));
                    saved.save(getApplicationContext());
                    runOnUiThread(()->{connection=saved;if(!isFinishing()){dialog.dismiss();Toast.makeText(this,"Connected to Aura on "+saved.pcName,Toast.LENGTH_LONG).show();}});
                }catch(Exception error){runOnUiThread(()->{
                    if(!isFinishing()){input.setError("Couldn't pair: "+error.getMessage());dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);}
                });}
            });
        }));dialog.show();
    }

    private void requestListening() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
            return;
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 2);
            return;
        }
        // Called only from this visible activity, before the screen is locked.
        startForegroundService(new Intent(this, WakeListenerService.class));
    }

    @Override public void onRequestPermissionsResult(int request, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(request, permissions, results);
        if (request == 1) {
            if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) requestListening();
            else new AlertDialog.Builder(this).setTitle("Microphone access")
                    .setMessage("Aura needs microphone access to hear ‘Hey Aura’. You can leave listening off.")
                    .setPositiveButton("OK", null).show();
        } else if (request == 2) {
            // Android can still show the running service in its task manager.
            startForegroundService(new Intent(this, WakeListenerService.class));
        }
    }

    @Override public void onResume() { super.onResume(); connection=PhoneConnection.load(this);visible = true; handler.post(refresh); }
    @Override public void onPause() { visible = false; handler.removeCallbacks(refresh); super.onPause(); }
    @Override public void onDestroy(){network.shutdown();super.onDestroy();}
}
