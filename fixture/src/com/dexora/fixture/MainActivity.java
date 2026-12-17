package com.dexora.fixture;
import android.app.Activity;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private static boolean useLargeText() { return false; }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        TextView title = new TextView(this);
        title.setText(getApplicationInfo().loadLabel(getPackageManager()));
        layout.addView(title);
        TextView mode = new TextView(this);
        boolean large = useLargeText();
        mode.setText(large ? "MODE: LARGE" : "MODE: DEFAULT");
        mode.setTextSize(large ? 24 : 14);
        mode.setContentDescription("DEXORA_TEXT_SIZE_PX=" + mode.getTextSize());
        layout.addView(mode);
        TextView regression = new TextView(this);
        regression.setText("UNCHANGED: READY");
        layout.addView(regression);
        setContentView(layout);
    }
}
