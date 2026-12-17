package com.dexora.fixture;
import android.app.Activity;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.TextView;

// Fixture v2 (P5 migration benchmark): the large-text flag is renamed and called from a helper,
// and a decoy flag with the identical shape (return false) is added. Applying a v1 spec must hit the
// renamed flag and must leave the decoy ("BETA: OFF") untouched.
public final class MainActivity extends Activity {
    private static boolean largeModeEnabled() { return false; }
    private static boolean betaBannerEnabled() { return false; }

    private TextView modeView() {
        TextView mode = new TextView(this);
        boolean large = largeModeEnabled();
        mode.setText(large ? "MODE: LARGE" : "MODE: DEFAULT");
        mode.setTextSize(large ? 24 : 14);
        mode.setContentDescription("DEXORA_TEXT_SIZE_PX=" + mode.getTextSize());
        return mode;
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        TextView title = new TextView(this);
        title.setText(getApplicationInfo().loadLabel(getPackageManager()));
        layout.addView(title);
        layout.addView(modeView());
        TextView regression = new TextView(this);
        regression.setText("UNCHANGED: READY");
        layout.addView(regression);
        TextView beta = new TextView(this);
        beta.setText(betaBannerEnabled() ? "BETA: ON" : "BETA: OFF");
        layout.addView(beta);
        setContentView(layout);
    }
}
