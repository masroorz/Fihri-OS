#include "fihrisource.h"
#include <QDir>
#include <QFile>
#include <QTextStream>
#include <QDesktopServices>
#include <QUrl>
#include <QDebug>

static const char *CATALOG_DIR = "/etc/fihri/smart-store/catalog/apps";
static const char *BACKEND = "/usr/local/sbin/fihri-app-install";

FihriSource::FihriSource()
{
}

QStringList FihriSource::catalogFiles()
{
    QStringList out;
    QDir d(CATALOG_DIR);
    if (!d.exists())
        return out;
    for (const QString &f : d.entryList(QStringList() << "*.yml", QDir::Files))
        out << d.absoluteFilePath(f);
    return out;
}

// Minimal YAML subset reader (top-level `key: value` only — matches our schema).
QMap<QString, QString> FihriSource::readRecipe(const QString &path)
{
    QMap<QString, QString> m;
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly | QIODevice::Text))
        return m;
    QTextStream in(&f);
    while (!in.atEnd()) {
        QString line = in.readLine();
        if (line.startsWith(" ") || line.startsWith("\t") || !line.contains(":"))
            continue;
        int ci = line.indexOf(":");
        QString k = line.left(ci).trimmed();
        QString v = line.mid(ci + 1).trimmed();
        if ((v.startsWith("\"") && v.endsWith("\"")) || (v.startsWith("'") && v.endsWith("'")))
            v = v.mid(1, v.length() - 2);
        if (!k.isEmpty() && !m.contains(k))
            m[k] = v;
    }
    return m;
}

QList<App*> FihriSource::loadCatalog()
{
    QList<App*> apps;
    for (const QString &path : catalogFiles()) {
        QMap<QString, QString> r = readRecipe(path);
        if (r.value("id").isEmpty() || r.value("name").isEmpty())
            continue;
        QString status = r.value("status");
        if (status == "blocked" || status == "recipe")
            continue; // not installable yet — never list unshippable entries
        App *app = new App;
        app->source = this;
        app->id = "fihri:" + r.value("id");
        app->package = r.value("prebuilt.deb", r.value("id"));
        app->name = r.value("name");
        app->description = r.value("details", r.value("description"));
        app->developer = "Fihri Smart Store";
        app->hasMetadata = true;
        app->fullData = true;
        QProcess dpkg;
        dpkg.start("dpkg-query", QStringList() << "-W" << "-f=${Status}" << app->package);
        dpkg.waitForFinished(5000);
        QString st = QString::fromUtf8(dpkg.readAllStandardOutput());
        app->state = st.contains("install ok installed") ? App::Installed : App::NotInstalled;
        if (status == "guided-only")
            app->state = App::NotInstalled; // guided: never installed by us
        apps << app;
    }
    return apps;
}

void FihriSource::getInstalled()
{
    QList<App*> mine;
    for (App *a : loadCatalog()) {
        if (a->state == App::Installed)
            mine << a;
    }
    emit gotInstalled(mine);
}

void FihriSource::getUpdates(bool refreshCache)
{
    Q_UNUSED(refreshCache);
    // Conservative v1: Update Center's FIHRI-APPSLANE join already surfaces
    // app updates; avoid double-reporting here.
    emit gotUpdates(QList<App*>());
}

void FihriSource::getFullData(App *app)
{
    emit gotFullData(app);
}

void FihriSource::runBackend(App *app, const QStringList &args)
{
    app->state = App::Installing;
    emit stateChanged(app);
    emit percentageChanged(app, 5);
    QProcess *p = new QProcess(this);
    connect(p, QOverload<int, QProcess::ExitStatus>::of(&QProcess::finished),
            this, [this, app, p](int rc, QProcess::ExitStatus) {
        QString out = QString::fromUtf8(p->readAllStandardOutput());
        Q_UNUSED(out);
        p->deleteLater();
        QProcess dpkg;
        dpkg.start("dpkg-query", QStringList() << "-W" << "-f=${Status}" << app->package);
        dpkg.waitForFinished(5000);
        QString st = QString::fromUtf8(dpkg.readAllStandardOutput());
        if (rc == 0 && st.contains("install ok installed")) {
            app->state = App::Installed;
        } else {
            app->state = App::NotInstalled;
        }
        emit percentageChanged(app, 100);
        emit stateChanged(app);
        emit installFinished(app);
    });
    p->start(BACKEND, args);
    if (!p->waitForStarted(10000)) {
        app->state = App::NotInstalled;
        emit stateChanged(app);
        error("Smart Store backend did not start. Is fihri-service-pack-1 installed?");
    }
}
void FihriSource::install(App *app)
{
    // Guided entries: open the vendor page, never install.
    QString rid = app->id.mid(QString("fihri:").length());
    for (const QString &path : catalogFiles()) {
        QMap<QString, QString> r = readRecipe(path);
        if (r.value("id") != rid)
            continue;
        if (r.value("status") == "guided-only") {
            QString url = r.value("purchase_url");
            if (!url.isEmpty())
                QDesktopServices::openUrl(QUrl(url));
            emit installFinished(app); // state stays NotInstalled by design
            return;
        }
    }
    preventingClose = true;
    runBackend(app, QStringList() << rid);
}

void FihriSource::uninstall(App *app)
{
    QProcess *p = new QProcess(this);
    connect(p, QOverload<int, QProcess::ExitStatus>::of(&QProcess::finished),
            this, [this, app, p](int, QProcess::ExitStatus) {
        p->deleteLater();
        app->state = App::NotInstalled;
        emit stateChanged(app);
        emit uninstallFinished(app);
    });
    // IRON-3: removal is plain apt — removes the app, never the catalog.
    p->start("pkexec", QStringList() << "apt-get" << "remove" << "-y" << app->package);
}

void FihriSource::launch(App *app)
{
    QProcess::startDetached("gtk-launch", QStringList() << app->package);
    Q_UNUSED(app);
}

void FihriSource::search(QString query)
{
    QList<App*> hits;
    for (App *a : loadCatalog()) {
        if (a->name.contains(query, Qt::CaseInsensitive) ||
            a->description.contains(query, Qt::CaseInsensitive) ||
            a->id.contains(query, Qt::CaseInsensitive))
            hits << a;
    }
    emit searchFinished(hits);
}

void FihriSource::update()
{
    emit updateFinished();
}

App *FihriSource::appFromUrl(QUrl url)
{
    if (url.scheme() != "fihri")
        return nullptr;
    for (App *a : loadCatalog()) {
        if (a->id == "fihri:" + url.path())
            return a;
    }
    return nullptr;
}
