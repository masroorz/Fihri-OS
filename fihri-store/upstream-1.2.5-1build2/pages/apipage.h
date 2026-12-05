#ifndef APIPAGE_H
#define APIPAGE_H

#include <QWidget>
#include <QVBoxLayout>
#include <QComboBox>
#include <QLineEdit>
#include <QLabel>
#include <QPushButton>
#include "mainwindow.h"

// Fihri Store: native Settings → API page (IRON-4).
// Provider dropdown (CanRouter AI default), editable endpoint, hidden key
// entry piped to fihri-ai-vault via stdin (never argv/log), Save/Delete,
// Get-key link, Saved/No-key status. Lives in the sidebar stack — no
// separate window, no separate launcher.
class ApiPage : public QWidget
{
    Q_OBJECT

public:
    ApiPage(MainWindow *parent);
private slots:
    void onProviderChanged(int index);
    void onSave();
    void onDelete();
    void refreshStatus();
private:
    QComboBox *providerBox;
    QLineEdit *endpointEdit;
    QLineEdit *keyEdit;
    QLabel *statusLabel;
    QStringList providerIds;
    QStringList providerEndpoints;
};

#endif // APIPAGE_H
