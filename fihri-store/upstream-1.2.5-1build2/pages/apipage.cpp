#include "pages/apipage.h"
#include <QHBoxLayout>
#include <QFormLayout>
#include <QProcess>
#include <QDesktopServices>
#include <QUrl>

ApiPage::ApiPage(MainWindow *parent)
    : QWidget(parent)
{
    Q_UNUSED(parent);
    QVBoxLayout *layout = new QVBoxLayout;
    layout->setAlignment(Qt::AlignTop);
    setLayout(layout);

    QLabel *title = new QLabel(tr("AI Providers"));
    title->setStyleSheet("font-size: 18px; font-weight: bold;");
    layout->addWidget(title);
    QLabel *sub = new QLabel(tr("Settings → API. Keys are stored encrypted in the login keyring, never in config files."));
    sub->setWordWrap(true);
    layout->addWidget(sub);

    QFormLayout *form = new QFormLayout;
    providerBox = new QComboBox(this);
    providerBox->addItem("CanRouter AI", "canrouter");
    providerBox->addItem("OpenAI-compatible", "openai-compatible");
    providerIds << "canrouter" << "openai-compatible";
    providerEndpoints << "https://api.canrouter.ai/v1" << "";
    form->addRow(tr("AI Provider"), providerBox);

    endpointEdit = new QLineEdit("https://api.canrouter.ai/v1", this);
    form->addRow(tr("Endpoint"), endpointEdit);

    keyEdit = new QLineEdit(this);
    keyEdit->setEchoMode(QLineEdit::Password);
    keyEdit->setPlaceholderText(tr("paste key — never shown, stored in vault"));
    form->addRow(tr("API key"), keyEdit);
    layout->addLayout(form);

    QHBoxLayout *btns = new QHBoxLayout;
    QPushButton *saveBtn = new QPushButton(tr("Save"), this);
    QPushButton *delBtn = new QPushButton(tr("Delete"), this);
    QPushButton *getBtn = new QPushButton(tr("Get key →"), this);
    btns->addWidget(saveBtn);
    btns->addWidget(delBtn);
    btns->addWidget(getBtn);
    btns->addStretch();
    layout->addLayout(btns);

    statusLabel = new QLabel(this);
    statusLabel->setWordWrap(true);
    layout->addWidget(statusLabel);
    layout->addStretch();

    connect(providerBox, QOverload<int>::of(&QComboBox::currentIndexChanged),
            this, &ApiPage::onProviderChanged);
    connect(saveBtn, &QPushButton::clicked, this, &ApiPage::onSave);
    connect(delBtn, &QPushButton::clicked, this, &ApiPage::onDelete);
    connect(getBtn, &QPushButton::clicked, this, []() {
        QDesktopServices::openUrl(QUrl("https://canrouter.ai/discounted-models"));
    });
    refreshStatus();
}

void ApiPage::onProviderChanged(int index)
{
    if (index >= 0 && index < providerEndpoints.size() && !providerEndpoints[index].isEmpty())
        endpointEdit->setText(providerEndpoints[index]);
    refreshStatus();
}

void ApiPage::onSave()
{
    QString pid = providerBox->currentData().toString();
    QString ep = endpointEdit->text().trimmed();
    QProcess vault;
    vault.start("/usr/local/sbin/fihri-ai-vault", QStringList() << "save" << pid << ep);
    if (!vault.waitForStarted(5000)) {
        statusLabel->setText(tr("Save failed: vault helper not running."));
        return;
    }
    vault.write((keyEdit->text() + "\n").toUtf8());
    vault.closeWriteChannel();
    vault.waitForFinished(30000);
    keyEdit->clear();
    QString out = QString::fromUtf8(vault.readAllStandardOutput()).trimmed();
    if (vault.exitCode() == 0)
        statusLabel->setText(tr("Saved ✓ ") + out.right(160));
    else
        statusLabel->setText(tr("Save failed: ") + out.right(160));
    refreshStatus();
}

void ApiPage::onDelete()
{
    QString pid = providerBox->currentData().toString();
    QProcess vault;
    vault.start("/usr/local/sbin/fihri-ai-vault", QStringList() << "delete" << pid);
    vault.waitForFinished(30000);
    statusLabel->setText(QString::fromUtf8(vault.readAllStandardOutput()).trimmed().right(200));
    refreshStatus();
}

void ApiPage::refreshStatus()
{
    QString pid = providerBox->currentData().toString();
    QProcess vault;
    vault.start("/usr/local/sbin/fihri-ai-vault", QStringList() << "list");
    vault.waitForFinished(30000);
    QString out = QString::fromUtf8(vault.readAllStandardOutput());
    if (vault.exitCode() == 0 && out.contains(pid.split(":")[0]))
        statusLabel->setText(tr("Saved ✓ (%1 in login keyring)").arg(pid));
    else
        statusLabel->setText(tr("No key saved for this provider — paste + Save."));
}
