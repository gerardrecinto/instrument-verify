using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace RunController.Tests;

[TestClass]
public class RunControllerTests
{
    private static async Task<InstrumentStatus> WaitFor(InstrumentClient c, string state)
    {
        for (var i = 0; i < 100; i++)
        {
            var s = await c.StatusAsync();
            if (s.State == state) return s;
            await Task.Delay(20);
        }
        throw new AssertFailedException($"never reached {state}");
    }

    [TestMethod, TestCategory("REQ-001")]
    public async Task Start_is_rejected_until_primed_and_loaded()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        Assert.AreEqual("E_STATE", (await Assert.ThrowsExceptionAsync<InstrumentException>(() => c.StartAsync(3))).Code);
        await c.PrimeAsync();
        Assert.AreEqual("E_STATE", (await Assert.ThrowsExceptionAsync<InstrumentException>(() => c.StartAsync(3))).Code);
        await c.LoadAsync();
        Assert.AreEqual("RUNNING", (await c.StartAsync(3)).State);
    }

    [TestMethod, TestCategory("REQ-002")]
    public async Task Run_completes_every_cycle()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        await c.PrimeAsync();
        await c.LoadAsync();
        await c.StartAsync(5);
        var done = await WaitFor(c, "DONE");
        Assert.AreEqual(5, done.Cycle);
    }

    [TestMethod, TestCategory("REQ-003")]
    public async Task Abort_stops_a_running_run()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        await c.PrimeAsync();
        await c.LoadAsync();
        await c.StartAsync(100);
        Assert.AreEqual("ABORTED", (await c.AbortAsync()).State);
        await Task.Delay(100);
        Assert.AreEqual("ABORTED", (await c.StatusAsync()).State);
    }

    [TestMethod, TestCategory("REQ-004")]
    public async Task Temperature_excursion_halts_the_run()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        await c.PrimeAsync();
        await c.LoadAsync();
        await c.InjectAsync("temp_high");
        await c.StartAsync(50);
        var s = await WaitFor(c, "FAULT");
        Assert.AreEqual("E_TEMP", s.Error);
        Assert.IsTrue(s.Cycle < 50);
    }

    [TestMethod, TestCategory("REQ-005")]
    public async Task Stage_fault_on_load_leaves_instrument_unloaded()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        await c.PrimeAsync();
        await c.InjectAsync("stage_stuck");
        Assert.AreEqual("E_STAGE", (await Assert.ThrowsExceptionAsync<InstrumentException>(() => c.LoadAsync())).Code);
        Assert.AreEqual("PRIMED", (await c.StatusAsync()).State);
    }

    [TestMethod, TestCategory("REQ-006")]
    public async Task Unresponsive_instrument_times_out_within_the_budget()
    {
        using var sim = new SimProcess(hangSeconds: 3);
        var c = sim.Client(timeoutMs: 300);
        await c.InjectAsync("hang");
        var watch = System.Diagnostics.Stopwatch.StartNew();
        var ex = await Assert.ThrowsExceptionAsync<InstrumentException>(() => c.StatusAsync());
        Assert.AreEqual("E_TIMEOUT", ex.Code);
        Assert.IsTrue(watch.ElapsedMilliseconds < 1500, $"took {watch.ElapsedMilliseconds} ms");
    }

    [TestMethod, TestCategory("REQ-007")]
    public async Task Dropped_link_is_reported_and_next_command_reconnects()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        await c.InjectAsync("drop");
        await Assert.ThrowsExceptionAsync<ConnectionLostException>(() => c.StatusAsync());
        Assert.AreEqual("IDLE", (await c.StatusAsync()).State);
    }

    [TestMethod, TestCategory("REQ-008")]
    public async Task Unknown_command_is_rejected_without_changing_state()
    {
        using var sim = new SimProcess();
        var c = sim.Client();
        await c.PrimeAsync();
        Assert.AreEqual("E_UNKNOWN", (await Assert.ThrowsExceptionAsync<InstrumentException>(() => c.RawAsync("FORMAT_DISK"))).Code);
        Assert.AreEqual("PRIMED", (await c.StatusAsync()).State);
    }
}
