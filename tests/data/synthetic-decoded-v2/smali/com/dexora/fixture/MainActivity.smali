.class public final Lcom/dexora/fixture/MainActivity;
.super Landroid/app/Activity;
.source "MainActivity.java"


# direct methods
.method public constructor <init>()V
    .registers 1

    invoke-direct {p0}, Landroid/app/Activity;-><init>()V

    return-void
.end method

.method private static betaBannerEnabled()Z
    .registers 1

    const/4 v0, 0x0

    return v0
.end method

.method private static largeModeEnabled()Z
    .registers 1

    const/4 v0, 0x0

    return v0
.end method

.method private modeView()Landroid/widget/TextView;
    .registers 4

    new-instance v0, Landroid/widget/TextView;

    invoke-direct {v0, p0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    invoke-static {}, Lcom/dexora/fixture/MainActivity;->largeModeEnabled()Z

    move-result v1

    if-eqz v1, :cond_0

    const-string v2, "MODE: LARGE"

    goto :goto_0

    :cond_0
    const-string v2, "MODE: DEFAULT # not a comment"

    :goto_0
    invoke-virtual {v0, v2}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    const-string v2, "DEXORA_TEXT_SIZE_PX="

    return-object v0
.end method


# virtual methods
.method public onCreate(Landroid/os/Bundle;)V
    .registers 6

    invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V

    invoke-direct {p0}, Lcom/dexora/fixture/MainActivity;->modeView()Landroid/widget/TextView;

    move-result-object v0

    const v3, 0x7f010000

    const-string v1, "UNCHANGED: READY"

    invoke-static {}, Lcom/dexora/fixture/MainActivity;->betaBannerEnabled()Z

    move-result v2

    if-eqz v2, :cond_0

    const-string v2, "BETA: ON"

    goto :goto_0

    :cond_0
    const-string v2, "BETA: OFF"

    :goto_0
    return-void
.end method
