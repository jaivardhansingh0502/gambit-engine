package com.gambitchess.app;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(GambitHotspotPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
