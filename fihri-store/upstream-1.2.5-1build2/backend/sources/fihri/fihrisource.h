#ifndef FIHRISOURCE_H
#define FIHRISOURCE_H

#include "backend/sourcemanager.h"
#include <QProcess>

// FihriSource — Smart Store lane as a native Store source (IRON-1/IRON-5/IRON-6).
// Reads the installed catalog (/etc/fihri/smart-store/catalog/apps/*.yml)
// and exposes our apps alongside PackageKit: prebuilt/apt/external/guided.
// Install delegates to /usr/local/sbin/fihri-app-install (polkit-gated,
// space-preflighted, sandboxed); Status is reported via percentageChanged +
// stateChanged on the App. Guided entries never install — they open the
// vendor URL and report NEEDS_VENDOR_INSTALL. No license logic anywhere:
// the backend integrates what the user legitimately has.
class FihriSource : public Source
{
    Q_OBJECT

public:
    FihriSource();
    QString name() override { return "Fihri"; }
    void getInstalled() override;
    void getUpdates(bool refreshCache = false) override;
    void getFullData(App *app) override;
    void install(App *app) override;
    void uninstall(App *app) override;
    void launch(App *app) override;
    void search(QString query) override;
    void update() override;
    QStringList urlSchemes() override { return QStringList() << "fihri"; }
    App *appFromUrl(QUrl url) override;
private:
    QList<App*> loadCatalog();
    QStringList catalogFiles();
    QMap<QString, QString> readRecipe(const QString &path);
    void runBackend(App *app, const QStringList &args);
};

#endif // FIHRISOURCE_H
