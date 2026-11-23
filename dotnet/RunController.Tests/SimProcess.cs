using System.Diagnostics;

namespace RunController.Tests;

/// <summary>Starts the Python instrument stand-in on a free port. Each test gets its own, so no test depends on another.</summary>
public sealed class SimProcess : IDisposable
{
    private readonly Process _proc;
    public int Port { get; }

    public SimProcess(int cycleMs = 20, double hangSeconds = 2)
    {
        var root = FindRoot();
        var python = Environment.GetEnvironmentVariable("INSTRUMENT_SIM_PYTHON") ?? "python3";
        var psi = new ProcessStartInfo(python)
        {
            RedirectStandardOutput = true,
            UseShellExecute = false,
        };
        psi.ArgumentList.Add(Path.Combine(root, "sim", "instrument_sim.py"));
        psi.ArgumentList.Add("--port");
        psi.ArgumentList.Add("0");
        psi.ArgumentList.Add("--cycle-ms");
        psi.ArgumentList.Add(cycleMs.ToString());
        psi.ArgumentList.Add("--hang-s");
        psi.ArgumentList.Add(hangSeconds.ToString(System.Globalization.CultureInfo.InvariantCulture));
        _proc = Process.Start(psi) ?? throw new InvalidOperationException($"could not start {python}; set INSTRUMENT_SIM_PYTHON");
        var first = _proc.StandardOutput.ReadLine() ?? throw new InvalidOperationException("simulator printed nothing");
        Port = int.Parse(first.Split(' ')[1], System.Globalization.CultureInfo.InvariantCulture);
    }

    public InstrumentClient Client(int timeoutMs = 1000) => new("127.0.0.1", Port, TimeSpan.FromMilliseconds(timeoutMs));

    public void Dispose()
    {
        _proc.Kill();
        _proc.Dispose();
    }

    private static string FindRoot()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null && !File.Exists(Path.Combine(dir.FullName, "requirements.csv"))) dir = dir.Parent;
        return dir?.FullName ?? throw new DirectoryNotFoundException("requirements.csv not found above the test binary");
    }
}
