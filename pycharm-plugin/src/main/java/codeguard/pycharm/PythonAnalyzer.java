package codeguard.pycharm;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.intellij.execution.ExecutionException;
import com.intellij.execution.configurations.GeneralCommandLine;
import com.intellij.execution.process.CapturingProcessHandler;
import com.intellij.execution.process.ProcessOutput;
import com.intellij.openapi.progress.ProcessCanceledException;
import com.intellij.openapi.progress.ProgressIndicator;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

final class PythonAnalyzer {
    record Diagnostic(Integer line, String rule, String message) {}

    private PythonAnalyzer() {}

    static List<Diagnostic> analyze(String python, String source, ProgressIndicator indicator) throws IOException {
        Path directory = Files.createTempDirectory("codeguard-");
        Path analyzer = directory.resolve("codeguard.pyz");
        Path snapshot = directory.resolve("source.py");
        try {
            try (InputStream archive = PythonAnalyzer.class.getResourceAsStream("/codeguard.pyz")) {
                if (archive == null) {
                    throw new IllegalStateException("В плагине отсутствует Python-анализатор.");
                }
                Files.copy(archive, analyzer);
            }
            Files.writeString(snapshot, source);
            indicator.checkCanceled();

            GeneralCommandLine command = new GeneralCommandLine(
                python, "-I", "-B", "-X", "utf8", analyzer.toString(), "--json", snapshot.toString()
            ).withCharset(StandardCharsets.UTF_8).withWorkDirectory(directory.toFile());
            CapturingProcessHandler handler;
            try {
                handler = new CapturingProcessHandler(command);
            } catch (ExecutionException error) {
                throw new IllegalStateException(
                    "Не удалось запустить Python. Проверьте интерпретатор в настройках проекта PyCharm.", error
                );
            }

            ProcessOutput output = handler.runProcessWithProgressIndicator(indicator, 30_000, true);
            if (output.isCancelled()) {
                throw new ProcessCanceledException();
            }
            if (output.isTimeout()) {
                throw new IllegalStateException("Проверка заняла больше 30 секунд.");
            }
            if (output.getExitCode() != 0) {
                String message = output.getStderr().lines()
                    .filter(line -> !line.isBlank())
                    .reduce((previous, current) -> current)
                    .orElse("Анализатор завершился с кодом " + output.getExitCode() + ".");
                throw new IllegalStateException(message);
            }

            List<Diagnostic> diagnostics = new ArrayList<>();
            for (JsonElement element : JsonParser.parseString(output.getStdout()).getAsJsonArray()) {
                JsonObject issue = element.getAsJsonObject();
                JsonElement line = issue.get("line");
                diagnostics.add(new Diagnostic(
                    line == null || line.isJsonNull() ? null : line.getAsInt(),
                    issue.get("rule").getAsString(),
                    issue.get("message").getAsString()
                ));
            }
            return diagnostics;
        } finally {
            Files.deleteIfExists(snapshot);
            Files.deleteIfExists(analyzer);
            Files.deleteIfExists(directory);
        }
    }
}
