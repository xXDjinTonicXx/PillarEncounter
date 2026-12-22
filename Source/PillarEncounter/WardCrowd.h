#pragma once

class UWorld;

// Called only while the lift is at street level. Zero replays the same walk.
void TickWardCrowd(UWorld& World, float ElapsedSeconds);
