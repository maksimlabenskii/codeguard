package codeguard.pycharm;

import codeguard.pycharm.PythonAnalyzer.Diagnostic;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.fileEditor.OpenFileDescriptor;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.progress.Task;
import com.intellij.openapi.project.DumbAware;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowFactory;
import com.intellij.ui.components.JBLabel;
import com.intellij.ui.components.JBScrollPane;
import com.intellij.ui.components.JBTextField;
import com.intellij.ui.content.ContentFactory;
import com.intellij.ui.table.JBTable;
import com.intellij.util.ui.JBUI;
import org.jetbrains.annotations.NotNull;

import javax.swing.AbstractAction;
import javax.swing.JButton;
import javax.swing.JPanel;
import javax.swing.KeyStroke;
import javax.swing.ListSelectionModel;
import javax.swing.table.AbstractTableModel;
import java.awt.BorderLayout;
import java.awt.FlowLayout;
import java.awt.event.ActionEvent;
import java.awt.event.KeyEvent;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Objects;

public final class CodeGuardToolWindowFactory implements ToolWindowFactory, DumbAware {
    @Override
    public void createToolWindowContent(@NotNull Project project, @NotNull ToolWindow toolWindow) {
        CodeGuardPanel panel = new CodeGuardPanel(project);
        toolWindow.getContentManager().addContent(ContentFactory.getInstance().createContent(panel, "", false));
    }

    private static final class CodeGuardPanel extends JPanel {
        private static final String PYTHON_PATH_KEY = "codeguard.pythonPath";
        private static final String DEFAULT_PYTHON = SystemInfo.isWindows ? "python" : "python3";

        private final Project project;
        private final PropertiesComponent preferences;
        private final JBTextField pythonPath;
        private final JButton checkButton = new JButton("Проверить текущий файл");
        private final JBLabel status = new JBLabel("Откройте Python-файл и запустите проверку.");
        private final DiagnosticTableModel results = new DiagnosticTableModel();
        private final JBTable table = new JBTable(results);
        private VirtualFile checkedFile;
        private long checkedVersion;

        private CodeGuardPanel(Project project) {
            super(new BorderLayout(0, JBUI.scale(6)));
            this.project = project;
            preferences = PropertiesComponent.getInstance(project);
            pythonPath = new JBTextField(preferences.getValue(PYTHON_PATH_KEY, DEFAULT_PYTHON), 26);

            setBorder(JBUI.Borders.empty(6));
            JPanel controls = new JPanel(new FlowLayout(FlowLayout.LEADING, JBUI.scale(6), 0));
            JBLabel pythonLabel = new JBLabel("Python");
            pythonLabel.setLabelFor(pythonPath);
            pythonPath.setToolTipText("Команда или полный путь к локальному интерпретатору Python");
            controls.add(checkButton);
            controls.add(pythonLabel);
            controls.add(pythonPath);
            add(controls, BorderLayout.NORTH);
            add(new JBScrollPane(table), BorderLayout.CENTER);
            add(status, BorderLayout.SOUTH);

            table.setSelectionMode(ListSelectionModel.SINGLE_SELECTION);
            table.getColumnModel().getColumn(0).setPreferredWidth(JBUI.scale(65));
            table.getColumnModel().getColumn(0).setMaxWidth(JBUI.scale(100));
            table.getColumnModel().getColumn(1).setPreferredWidth(JBUI.scale(230));
            table.getColumnModel().getColumn(2).setPreferredWidth(JBUI.scale(400));
            table.addMouseListener(new MouseAdapter() {
                @Override
                public void mouseClicked(MouseEvent event) {
                    if (event.getButton() == MouseEvent.BUTTON1 && event.getClickCount() == 2) {
                        navigate(table.rowAtPoint(event.getPoint()));
                    }
                }
            });
            table.getInputMap().put(KeyStroke.getKeyStroke(KeyEvent.VK_ENTER, 0), "openDiagnostic");
            table.getActionMap().put("openDiagnostic", new AbstractAction() {
                @Override
                public void actionPerformed(ActionEvent event) {
                    navigate(table.getSelectedRow());
                }
            });
            checkButton.addActionListener(event -> checkCurrentFile());
        }

        private void checkCurrentFile() {
            Editor editor = FileEditorManager.getInstance(project).getSelectedTextEditor();
            Document document = editor == null ? null : editor.getDocument();
            VirtualFile file = document == null ? null : FileDocumentManager.getInstance().getFile(document);
            if (file == null || !"py".equalsIgnoreCase(file.getExtension())) {
                status.setText("Откройте файл с расширением .py.");
                return;
            }
            String python = pythonPath.getText().strip();
            if (python.isEmpty()) {
                status.setText("Укажите команду или путь к Python.");
                return;
            }
            preferences.setValue(PYTHON_PATH_KEY, python, DEFAULT_PYTHON);

            String source = document.getText();
            long version = document.getModificationStamp();
            checkedFile = null;
            results.replace(List.of());
            checkButton.setEnabled(false);
            status.setText("Проверяется " + file.getName() + "…");
            new Task.Backgroundable(project, "CodeGuard", true) {
                private List<Diagnostic> diagnostics = List.of();

                @Override
                public void run(@NotNull ProgressIndicator indicator) {
                    indicator.setIndeterminate(true);
                    try {
                        diagnostics = PythonAnalyzer.analyze(python, source, indicator);
                    } catch (IOException error) {
                        throw new UncheckedIOException(error.getMessage(), error);
                    }
                }

                @Override
                public void onSuccess() {
                    if (project.isDisposed()) {
                        return;
                    }
                    if (!file.isValid() || document.getModificationStamp() != version) {
                        status.setText("Файл изменился во время проверки. Запустите её снова.");
                        return;
                    }
                    checkedFile = file;
                    checkedVersion = version;
                    results.replace(diagnostics.stream()
                        .sorted(Comparator.comparing(Diagnostic::line, Comparator.nullsLast(Comparator.naturalOrder())))
                        .toList());
                    status.setText(diagnostics.isEmpty()
                        ? file.getName() + ": замечаний нет."
                        : file.getName() + ": замечаний — " + diagnostics.size()
                            + ". Откройте строку двойным щелчком или Enter.");
                }

                @Override
                public void onThrowable(@NotNull Throwable error) {
                    if (!project.isDisposed()) {
                        status.setText(Objects.requireNonNullElse(error.getMessage(), "Не удалось выполнить проверку."));
                    }
                }

                @Override
                public void onCancel() {
                    if (!project.isDisposed()) {
                        status.setText("Проверка отменена.");
                    }
                }

                @Override
                public void onFinished() {
                    if (!project.isDisposed()) {
                        checkButton.setEnabled(true);
                    }
                }
            }.queue();
        }

        private void navigate(int row) {
            VirtualFile file = checkedFile;
            if (file == null || row < 0 || !file.isValid()) {
                return;
            }
            Integer line = results.lineAt(table.convertRowIndexToModel(row));
            Document document = FileDocumentManager.getInstance().getDocument(file);
            if (line == null || document == null) {
                return;
            }
            if (document.getModificationStamp() != checkedVersion) {
                status.setText("Файл изменился. Запустите проверку ещё раз.");
                return;
            }
            if (line >= 1 && line <= document.getLineCount()) {
                new OpenFileDescriptor(project, file, line - 1, 0).navigate(true);
            }
        }
    }

    private static final class DiagnosticTableModel extends AbstractTableModel {
        private static final List<String> COLUMNS = List.of("Строка", "Правило", "Сообщение");
        private static final Map<String, String> DESCRIPTIONS = Map.of(
            "01_BROAD_EXCEPTION", "Перехватывается слишком общий тип исключения.",
            "01_EMPTY_EXCEPTION", "Обработчик исключения содержит только pass.",
            "01_MISSING_RAISE_EXCEPTION", "В обработчике нет raise или распознанного логирования.",
            "02_SYNTAX_ERROR", "Синтаксическая ошибка.",
            "02_TOO_MANY_LOOPS", "Вложенность циклов больше двух.",
            "06_TOO_MANY_ARGUMENTS", "У функции больше четырёх параметров."
        );
        private List<Diagnostic> rows = List.of();

        private void replace(List<Diagnostic> diagnostics) {
            rows = diagnostics;
            fireTableDataChanged();
        }

        private Integer lineAt(int row) {
            return rows.get(row).line();
        }

        @Override
        public int getRowCount() {
            return rows.size();
        }

        @Override
        public int getColumnCount() {
            return COLUMNS.size();
        }

        @Override
        public String getColumnName(int column) {
            return COLUMNS.get(column);
        }

        @Override
        public Object getValueAt(int row, int column) {
            Diagnostic issue = rows.get(row);
            return switch (column) {
                case 0 -> Objects.toString(issue.line(), "");
                case 1 -> issue.rule();
                default -> issue.message().isBlank() ? DESCRIPTIONS.getOrDefault(issue.rule(), "") : issue.message();
            };
        }
    }
}
