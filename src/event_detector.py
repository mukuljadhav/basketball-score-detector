class EventDetector:
    def __init__(self):
        self.events = []
    
    def detect_events(self, validated_scores):
        """Detect scoring events from validated score timeline"""
        events = []
        
        for i in range(1, len(validated_scores)):
            current = validated_scores[i]
            previous = validated_scores[i-1]
            
            event = self._check_score_change(previous, current)
            if event:
                events.append(event)
        
        return events
    
    def _check_score_change(self, previous, current):
        """Check if score changed between frames"""
        prev_a = previous.get('team_a_score')
        prev_b = previous.get('team_b_score')
        curr_a = current.get('team_a_score')
        curr_b = current.get('team_b_score')
        
        if None in [prev_a, prev_b, curr_a, curr_b]:
            return None
        
        if curr_a > prev_a:
            points = curr_a - prev_a
            return {
                'timestamp': current['timestamp'],
                'event_type': 'score_change',
                'scoring_team': 'team_a',
                'points_scored': points,
                'score_before': f"{prev_a}-{prev_b}",
                'score_after': f"{curr_a}-{curr_b}",
                'game_clock': current.get('game_clock'),
                'period': current.get('period'),
                'play_type': self._infer_play_type(points)
            }
        
        if curr_b > prev_b:
            points = curr_b - prev_b
            return {
                'timestamp': current['timestamp'],
                'event_type': 'score_change',
                'scoring_team': 'team_b',
                'points_scored': points,
                'score_before': f"{prev_a}-{prev_b}",
                'score_after': f"{curr_a}-{curr_b}",
                'game_clock': current.get('game_clock'),
                'period': current.get('period'),
                'play_type': self._infer_play_type(points)
            }
        
        return None
    
    def _infer_play_type(self, points):
        """Infer type of play from points scored"""
        if points == 1:
            return 'free_throw'
        elif points == 2:
            return 'field_goal'
        elif points == 3:
            return 'three_pointer'
        else:
            return 'unknown'
