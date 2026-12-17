.class public final Lcom/dexora/fixture/MainActivity;
.super Landroid/app/Activity;
.source "MainActivity.java"


# direct methods
.method public constructor <init>()V
    .registers 1

    .line 7
    invoke-direct {p0}, Landroid/app/Activity;-><init>()V

    return-void
.end method

.method private static useLargeText()Z
    .registers 1

    .line 8
    const/4 v0, 0x0

    return v0
.end method


# virtual methods
.method public onCreate(Landroid/os/Bundle;)V
    .registers 8
    .param p1, "state"    # Landroid/os/Bundle;

    .annotation build Ldalvik/annotation/Example;
        value = "MODE: IGNORED"
    .end annotation

    .line 10
    invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V

    new-instance v0, Landroid/widget/TextView;

    invoke-direct {v0, p0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .local v0, "mode":Landroid/widget/TextView;
    invoke-static {}, Lcom/dexora/fixture/MainActivity;->useLargeText()Z

    move-result v1

    if-eqz v1, :cond_15

    const-string v2, "MODE: LARGE"

    goto :goto_17

    :cond_15
    const-string v2, "MODE: DEFAULT # not a comment"

    :goto_17
    invoke-virtual {v0, v2}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    const v3, 0x7f010000

    const-string v4, "UNCHANGED: READY"

    return-void
.end method
