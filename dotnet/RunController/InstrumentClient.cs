using System.Net.Sockets;
using System.Text;
using System.Text.Json;

namespace RunController;

public class InstrumentException : Exception
{
    public string Code { get; }
    public InstrumentException(string code) : base(code) => Code = code;
}

public sealed class ConnectionLostException : InstrumentException
{
    public ConnectionLostException() : base("E_LINK") { }
}

public sealed record InstrumentStatus(string State, int Cycle, int Total, double TempC, string? Error);

/// <summary>One command per connection, so a dropped link never leaves a half-open socket to reason about.</summary>
public sealed class InstrumentClient
{
    private readonly string _host;
    private readonly int _port;
    private readonly TimeSpan _timeout;

    public InstrumentClient(string host, int port, TimeSpan timeout)
    {
        _host = host;
        _port = port;
        _timeout = timeout;
    }

    public Task<InstrumentStatus> StatusAsync() => SendAsync(new { cmd = "STATUS" });
    public Task<InstrumentStatus> PrimeAsync() => SendAsync(new { cmd = "PRIME" });
    public Task<InstrumentStatus> LoadAsync() => SendAsync(new { cmd = "LOAD" });
    public Task<InstrumentStatus> StartAsync(int cycles) => SendAsync(new { cmd = "START", cycles });
    public Task<InstrumentStatus> AbortAsync() => SendAsync(new { cmd = "ABORT" });
    public Task<InstrumentStatus> RawAsync(string cmd) => SendAsync(new { cmd });
    public async Task InjectAsync(string fault) => await SendAsync(new { cmd = "INJECT", fault });

    private async Task<InstrumentStatus> SendAsync(object message)
    {
        using var cts = new CancellationTokenSource(_timeout);
        try
        {
            using var tcp = new TcpClient();
            await tcp.ConnectAsync(_host, _port, cts.Token);
            var stream = tcp.GetStream();
            var line = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(message) + "\n");
            await stream.WriteAsync(line, cts.Token);
            using var reader = new StreamReader(stream, Encoding.UTF8);
            var reply = await reader.ReadLineAsync().WaitAsync(cts.Token);
            if (reply is null) throw new ConnectionLostException();
            return Parse(reply);
        }
        catch (OperationCanceledException)
        {
            throw new InstrumentException("E_TIMEOUT");
        }
        catch (IOException)
        {
            throw new ConnectionLostException();
        }
    }

    private static InstrumentStatus Parse(string reply)
    {
        using var doc = JsonDocument.Parse(reply);
        var root = doc.RootElement;
        if (!root.GetProperty("ok").GetBoolean())
            throw new InstrumentException(root.GetProperty("error").GetString() ?? "E_UNKNOWN");
        if (!root.TryGetProperty("state", out var state))
            return new InstrumentStatus("", 0, 0, 0, null);
        return new InstrumentStatus(
            state.GetString() ?? "",
            root.GetProperty("cycle").GetInt32(),
            root.GetProperty("total").GetInt32(),
            root.GetProperty("temp_c").GetDouble(),
            root.GetProperty("error").GetString());
    }
}
