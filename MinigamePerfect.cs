using System;
using System.Collections.Generic;
using System.IO;
using HutongGames.PlayMaker;
using UnityEngine;

namespace NTRTrainer
{
    public static class Loader
    {
        private static readonly object Sync = new object();
        private static bool _subscribed;
        private static volatile bool _pendingSkip;
        private static volatile bool _pendingUnstick;
        private static readonly string LogPath = ResolveLogPath();

        private static string ResolveLogPath()
        {
            string asmLoc = typeof(Loader).Assembly.Location;
            string baseDir = !string.IsNullOrEmpty(asmLoc)
                ? Path.GetDirectoryName(asmLoc)
                : AppDomain.CurrentDomain.BaseDirectory;
            return Path.Combine(string.IsNullOrEmpty(baseDir) ? "." : baseDir, "minigame_debug.log");
        }

        public static void SkipAndWin()
        {
            lock (Sync)
            {
                _pendingSkip = true;
                EnsureSubscribed();
            }
        }

        public static void Unstick()
        {
            lock (Sync)
            {
                _pendingUnstick = true;
                EnsureSubscribed();
            }
        }

        public static void Enable()
        {
            SkipAndWin();
        }

        public static void Disable()
        {
            lock (Sync)
            {
                _pendingSkip = false;
                _pendingUnstick = false;
                if (_subscribed)
                {
                    Application.onBeforeRender -= OnBeforeRender;
                    _subscribed = false;
                }
            }
        }

        private static void EnsureSubscribed()
        {
            if (!_subscribed)
            {
                Application.onBeforeRender += OnBeforeRender;
                _subscribed = true;
            }
        }

        private static void OnBeforeRender()
        {
            bool doSkip;
            bool doUnstick;

            lock (Sync)
            {
                doSkip = _pendingSkip;
                doUnstick = _pendingUnstick;
                _pendingSkip = false;
                _pendingUnstick = false;
                if (!doSkip && !doUnstick)
                    return;
                if (_subscribed)
                {
                    Application.onBeforeRender -= OnBeforeRender;
                    _subscribed = false;
                }
            }

            if (doUnstick)
            {
                try
                {
                    ExecuteUnstick();
                }
                catch (Exception ex)
                {
                    WriteLog("Error in ExecuteUnstick: " + ex);
                }
            }

            if (doSkip)
            {
                try
                {
                    ExecuteSkipAndWin();
                }
                catch (Exception ex)
                {
                    WriteLog("Error in ExecuteSkipAndWin: " + ex);
                }
            }
        }

        private static void ExecuteUnstick()
        {
            Time.timeScale = 1f;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;

            var fsms = Fsm.FsmList;
            var logs = new List<string>();
            if (fsms != null)
            {
                for (int i = 0; i < fsms.Count; i++)
                {
                    Fsm fsm = fsms[i];
                    if (fsm == null || !fsm.Active)
                        continue;

                    try
                    {
                        fsm.Event("FINISHED");
                        fsm.Event("next");
                        logs.Add(string.Format("Unstick FSM '{0}' (state='{1}')", fsm.Name, fsm.ActiveStateName));
                    }
                    catch (Exception ex)
                    {
                        logs.Add(string.Format("Unstick FSM '{0}' error: {1}", fsm.Name, ex.Message));
                    }
                }
            }

            WriteLog(string.Format("[{0:HH:mm:ss}] Unstick executed (Time.timeScale=1):\n{1}",
                DateTime.Now, string.Join("\n", logs.ToArray())));
        }

        private static void BoostMinigameVariables(FsmVariables vars)
        {
            if (vars == null)
                return;

            if (vars.IntVariables != null)
            {
                foreach (var iv in vars.IntVariables)
                {
                    if (iv == null) continue;
                    string n = (iv.Name ?? "").ToLowerInvariant();
                    if (IsEnemyHpVar(n))
                    {
                        if (iv.Value > 0) iv.Value = 0;
                    }
                    else if (IsPositiveScoreVar(n))
                    {
                        if (iv.Value < 100) iv.Value = 100;
                    }
                }
            }

            if (vars.FloatVariables != null)
            {
                foreach (var fv in vars.FloatVariables)
                {
                    if (fv == null) continue;
                    string n = (fv.Name ?? "").ToLowerInvariant();
                    if (IsEnemyHpVar(n))
                    {
                        if (fv.Value > 0f) fv.Value = 0f;
                    }
                    else if (IsPositiveScoreVar(n))
                    {
                        if (fv.Value < 100f) fv.Value = 100f;
                    }
                }
            }
        }

        private static bool IsEnemyHpVar(string lowerName)
        {
            return (lowerName.Contains("thug") || lowerName.Contains("enemy")) && lowerName.Contains("hp");
        }

        private static bool IsPositiveScoreVar(string lowerName)
        {
            return lowerName.Contains("point")
                || lowerName.Contains("score")
                || lowerName.Contains("combo")
                || lowerName.Contains("correct")
                || lowerName.Contains("playerhp");
        }

        private static void ExecuteSkipAndWin()
        {
            Time.timeScale = 1f;
            var fsms = Fsm.FsmList;
            if (fsms == null)
            {
                WriteLog("Fsm.FsmList is null");
                return;
            }

            string[] priorityStates =
            {
                "Enable end game",
                "Send win",
                "Win",
                "Win convo",
                "Result Screen",
                "Game End Panel",
                "Complete",
                "Victory"
            };

            var logs = new List<string>();
            int triggered = 0;

            string thugLevelState = DetectThugLevelState(fsms);

            for (int i = 0; i < fsms.Count; i++)
            {
                Fsm fsm = fsms[i];
                if (fsm == null || !fsm.Active || fsm.States == null)
                    continue;

                BoostMinigameVariables(fsm.Variables);

                // Special handling for DLC-FightingMiniGame 'Win' FSM waiting in 'End game'
                if (string.Equals(fsm.Name, "Win", StringComparison.OrdinalIgnoreCase)
                    && string.Equals(fsm.ActiveStateName, "End game", StringComparison.OrdinalIgnoreCase))
                {
                    FsmState thugState = FindState(fsm, thugLevelState) ?? FindState(fsm, "Thug 1");
                    if (thugState != null && TrySetState(fsm, thugState.Name, logs))
                    {
                        triggered++;
                        continue;
                    }
                }

                FsmState targetState = null;
                foreach (string targetName in priorityStates)
                {
                    targetState = FindState(fsm, targetName);
                    if (targetState != null)
                        break;
                }

                if (targetState != null
                    && !string.Equals(fsm.ActiveStateName, targetState.Name, StringComparison.OrdinalIgnoreCase))
                {
                    if (TrySetState(fsm, targetState.Name, logs))
                        triggered++;
                }
                else
                {
                    logs.Add(string.Format("Active FSM '{0}' state='{1}'", fsm.Name, fsm.ActiveStateName));
                }
            }

            WriteLog(string.Format("[{0:HH:mm:ss}] Triggered {1} FSM(s):\n{2}",
                DateTime.Now, triggered, string.Join("\n", logs.ToArray())));
        }

        private static string DetectThugLevelState(List<Fsm> fsms)
        {
            for (int i = 0; i < fsms.Count; i++)
            {
                var f = fsms[i];
                if (f != null && f.Active && string.Equals(f.Name, "Thug Control", StringComparison.OrdinalIgnoreCase))
                {
                    string st = f.ActiveStateName ?? "";
                    if (st.Contains("2")) return "Thug 2";
                    if (st.Contains("3")) return "Thug 3";
                    break;
                }
            }
            return "Thug 1";
        }

        private static bool TrySetState(Fsm fsm, string stateName, List<string> logs)
        {
            try
            {
                string prev = fsm.ActiveStateName;
                fsm.SetState(stateName);
                logs.Add(string.Format("TRIGGERED FSM '{0}' ({1}) -> SetState('{2}')", fsm.Name, prev, stateName));
                return true;
            }
            catch (Exception ex)
            {
                logs.Add(string.Format("FAILED FSM '{0}' -> SetState('{1}'): {2}", fsm.Name, stateName, ex.Message));
                return false;
            }
        }

        private static FsmState FindState(Fsm fsm, string name)
        {
            for (int s = 0; s < fsm.States.Length; s++)
            {
                var st = fsm.States[s];
                if (st != null && string.Equals(st.Name, name, StringComparison.OrdinalIgnoreCase))
                    return st;
            }
            return null;
        }

        private static void WriteLog(string text)
        {
            try
            {
                string dir = Path.GetDirectoryName(LogPath);
                if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
                    Directory.CreateDirectory(dir);
                File.WriteAllText(LogPath, text);
            }
            catch
            {
            }
        }
    }
}
