import React from 'react';

interface ScoreCardProps {
  title: string;
  score: number;
  maxScore?: number;
  color?: 'blue' | 'green' | 'purple' | 'orange';
}

export function ScoreCard({ title, score, maxScore = 100, color = 'blue' }: ScoreCardProps) {
  const percentage = (score / maxScore) * 100;
  
  const colorClasses = {
    blue: 'text-blue-600 bg-blue-50 border-blue-200',
    green: 'text-green-600 bg-green-50 border-green-200',
    purple: 'text-purple-600 bg-purple-50 border-purple-200',
    orange: 'text-orange-600 bg-orange-50 border-orange-200'
  };

  const progressColors = {
    blue: 'bg-blue-600',
    green: 'bg-green-600',
    purple: 'bg-purple-600',
    orange: 'bg-orange-600'
  };

  const getScoreLabel = (pct: number) => {
    if (pct >= 90) return 'Excellent';
    if (pct >= 80) return 'Very Good';
    if (pct >= 70) return 'Good';
    if (pct >= 60) return 'Fair';
    return 'Needs Improvement';
  };

  return (
    <div className={`rounded-lg border-2 p-6 ${colorClasses[color]}`}>
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-sm font-medium text-gray-600 mb-1">{title}</h3>
          <div className="flex items-baseline">
            <span className={`text-4xl font-bold ${colorClasses[color].split(' ')[0]}`}>
              {score.toFixed(1)}
            </span>
            <span className="text-lg text-gray-500 ml-1">/ {maxScore}</span>
          </div>
        </div>
        <span className="text-xs font-semibold px-2 py-1 rounded bg-white">
          {getScoreLabel(percentage)}
        </span>
      </div>
      
      <div className="w-full bg-white rounded-full h-2">
        <div
          className={`h-2 rounded-full transition-all duration-500 ${progressColors[color]}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}
