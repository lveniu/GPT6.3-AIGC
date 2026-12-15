using System;
using System.IO;
using System.Text.Json;

namespace BearBaby;

enum Pose { Idle, Walk, Love, Eat, Play, Sleep, Work, Lift, Yawn }

sealed partial class Life
{
    public double Food { get; set; } = 78;
    public double Joy { get; set; } = 86;
    public int Scale { get; set; } = 2;
    public bool Roam { get; set; } = true;
    public bool Quiet { get; set; }
    public int FocusMinutes { get; set; } = 25;
    public DateTime FocusDay { get; set; }
    public int CompletedMinutes { get; set; }
    public string Note { get; set; } = "";
    public DateTime? Due { get; set; }
    public int WaterMinutes { get; set; }
    public int StretchMinutes { get; set; }
    public DateTime WaterDue { get; set; }
    public DateTime StretchDue { get; set; }
    public double? HomeLeft { get; set; }
    public double? HomeTop { get; set; }
    public DateTime Born { get; set; } = DateTime.Today;
    public DateTime Updated { get; set; } = DateTime.UtcNow;
    public int Days => Math.Max(1,(DateTime.Today - Born.Date).Days + 1);

    public static Life Read(string path)
    {
        try
        {
            var baby = JsonSerializer.Deserialize<Life>(File.ReadAllText(path)) ?? new Life();
            baby.Scale = Math.Clamp(baby.Scale,1,4);
            baby.FocusMinutes = Math.Clamp(baby.FocusMinutes,1,180);
            baby.Advance(DateTime.UtcNow);
            return baby;
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException) { return new Life(); }
    }

    public void Advance(DateTime now)
    {
        double minutes = Math.Max(0, (now - Updated).TotalMinutes);
        Food = Math.Clamp(Food - minutes / 4, 0, 100);
        Joy = Math.Clamp(Joy - minutes / 7, 0, 100);
        Updated = now;
    }

    public bool Save(string path)
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllText(path + ".tmp",JsonSerializer.Serialize(this));
            File.Move(path + ".tmp",path,true);
            return true;
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { return false; }
    }

    public void Interact(Pose action)
    {
        Advance(DateTime.UtcNow);
        if (action == Pose.Eat) Food = Math.Min(100, Food+30);
        if (action == Pose.Play) Food = Math.Max(0, Food-2);
        Joy = Math.Min(100, Joy + (action switch { Pose.Love => 6, Pose.Play => 15, Pose.Eat => 4, _ => 0 }));
    }

    public Pose Choose(uint idleSeconds, int hour, int roll)
    {
        if (idleSeconds >= 180 || ((hour >= 23 || hour < 7) && idleSeconds >= 30)) return Pose.Sleep;
        if (Food < 24 && roll < 40) return Pose.Idle;
        if (Joy < 35 && roll < 35) return Pose.Play;
        if (idleSeconds < 6 && roll < 30) return Pose.Work;
        if (roll < 46) return Pose.Yawn;
        if (roll < 65 && Roam) return Pose.Walk;
        if (roll < 75) return Pose.Play;
        return Pose.Idle;
    }
}
