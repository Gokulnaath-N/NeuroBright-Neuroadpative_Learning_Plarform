import React from 'react';
import { BriefcaseIcon, BuildingIcon, EyeIcon, ChartBarIcon, SearchIcon, PlusIcon, GraduationCapIcon, StarIcon, UserCircleIcon } from '../../components/ui/Icons';
import { useAuth } from '../../context/AuthContext';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

// A generic card component for the dashboard sections
const DashboardCard: React.FC<{ title: string; children: React.ReactNode; cta?: React.ReactNode }> = ({ title, children, cta }) => (
    <div className="bg-[#1c2128] border border-gray-700 rounded-lg overflow-hidden mb-4 shadow-xl shadow-black/30">
        <div className="p-6">
            <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-semibold text-gray-200">{title}</h2>
                {cta && <div>{cta}</div>}
            </div>
            {children}
        </div>
    </div>
);

const EmptyState: React.FC<{ message: string; buttonText: string; }> = ({ message, buttonText }) => (
    <div className="text-center py-8 px-4 border-2 border-dashed border-gray-600 rounded-lg">
        <p className="text-gray-400 mb-4">{message}</p>
        <button className="bg-blue-600 text-white font-semibold px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors flex items-center mx-auto">
            <PlusIcon className="w-5 h-5 mr-2" />
            {buttonText}
        </button>
    </div>
);

const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
        return (
            <div className="bg-[#1c2128] border border-gray-600 p-3 rounded-md shadow-lg shadow-black/50">
                <p className="text-gray-300 font-semibold">{`${label}`}</p>
                <p className="text-blue-400 font-bold">{`Attention Level: ${payload[0].value}%`}</p>
            </div>
        );
    }
    return null;
};


const PersonalDashboard: React.FC = () => {
    const { user, openAuthModal } = useAuth();

    if (!user) {
        return (
            <div className="bg-[#0d1117] min-h-screen flex items-center justify-center p-4">
                <div className="bg-[#1c2128] border border-gray-700 p-8 rounded-xl max-w-md w-full text-center">
                    <UserCircleIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
                    <h2 className="text-2xl font-bold text-white mb-2">Login Required</h2>
                    <p className="text-gray-400 mb-6">Create an account or login to view your personal neuroadaptive learning dashboard, metrics, and study history.</p>
                    <button
                        onClick={openAuthModal}
                        className="bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-8 rounded-lg transition-colors w-full"
                    >
                        Sign In / Sign Up
                    </button>
                </div>
            </div>
        );
    }

    // Format study sessions for the chart, reversing so oldest is left, newest right (assume API unshifts)
    const chartData = [...(user.studySessions || [])].reverse().map((session, index) => {
        const d = new Date(session.date);
        return {
            name: `${d.getMonth() + 1}/${d.getDate()}`,
            attention: session.attentionScore,
            topic: session.topic
        };
    });

    return (
        <div className="bg-[#0d1117] min-h-screen">
            <div className="container mx-auto px-4 md:px-8 py-8">
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    {/* --- LEFT COLUMN --- */}
                    <aside className="lg:col-span-1 space-y-8">
                        {/* Profile Card */}
                        <div className="bg-[#1c2128] border border-gray-700 rounded-lg overflow-hidden text-center shadow-xl shadow-black/30">
                            <div className="h-32 bg-gray-700 relative overflow-hidden">
                                {/* Abstract background design */}
                                <div className="absolute inset-0 opacity-20 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-blue-400 via-transparent to-transparent"></div>
                                <div className="absolute -bottom-12 left-1/2 -translate-x-1/2 w-24 h-24 bg-gray-800 rounded-full border-4 border-[#1c2128] flex items-center justify-center shadow-lg">
                                    <div className="w-full h-full rounded-full bg-gradient-to-tr from-blue-500 to-purple-600 flex items-center justify-center text-2xl font-bold text-white">
                                        {user.name.charAt(0).toUpperCase()}
                                    </div>
                                </div>
                            </div>
                            <div className="pt-16 pb-6 px-6">
                                <h1 className="text-2xl font-bold text-white">{user.name}</h1>
                                <p className="text-blue-400 font-medium">NeuroBright Alpha User</p>
                                <p className="text-sm text-gray-500 mt-2">{user.email}</p>
                            </div>
                            <div className="border-t border-gray-700 p-4 text-left bg-[#161b22]">
                                <div className="flex justify-between items-center py-2">
                                    <div className="flex items-center gap-2">
                                        <GraduationCapIcon className="w-5 h-5 text-gray-400" />
                                        <span className="font-semibold text-gray-300">Modules Completed</span>
                                    </div>
                                    <span className="font-bold text-blue-400 text-lg">{user.coursesCompleted || 0}</span>
                                </div>
                                <div className="flex justify-between items-center py-2">
                                    <div className="flex items-center gap-2">
                                        <StarIcon className="w-5 h-5 text-gray-400" />
                                        <span className="font-semibold text-gray-300">Skills Mastered</span>
                                    </div>
                                    <span className="font-bold text-purple-400 text-lg">{user.skillsMastered || 0}</span>
                                </div>
                            </div>
                        </div>

                        {/* Recent Topics Card */}
                        <DashboardCard title="Recent Topics">
                            {user.studySessions && user.studySessions.length > 0 ? (
                                <ul className="space-y-3">
                                    {user.studySessions.slice(0, 3).map((session, i) => (
                                        <li key={i} className="flex items-center gap-3 p-3 bg-[#0d1117] rounded-md border border-gray-700/50 hover:border-gray-600 transition-colors">
                                            <div className="bg-blue-900/40 p-2 rounded text-blue-400">
                                                <BriefcaseIcon className="w-5 h-5" />
                                            </div>
                                            <div>
                                                <p className="font-semibold text-gray-200">{session.topic}</p>
                                                <p className="text-xs text-gray-500">{new Date(session.date).toLocaleDateString()}</p>
                                            </div>
                                            <div className="ml-auto text-right">
                                                <span className="text-sm font-bold text-green-400">{session.attentionScore}%</span>
                                                <p className="text-[10px] text-gray-500 uppercase tracking-wider">Focus</p>
                                            </div>
                                        </li>
                                    ))}
                                </ul>
                            ) : (
                                <p className="text-gray-500 text-sm text-center py-4">No recent topics studied yet.</p>
                            )}
                        </DashboardCard>

                    </aside>

                    {/* --- RIGHT COLUMN (MAIN CONTENT) --- */}
                    <main className="lg:col-span-2 space-y-8">
                        <DashboardCard title="Cognitive Focus & Attention Waveform">
                            {chartData.length > 0 ? (
                                <div>
                                    <p className="text-sm text-gray-400 mb-6">
                                        Tracking your neurological attention level across recent study sessions. Higher peaks indicate deeper workflow state and better retention.
                                    </p>
                                    <div className="h-80 w-full mt-4">
                                        <ResponsiveContainer width="100%" height="100%">
                                            <AreaChart
                                                data={chartData}
                                                margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
                                            >
                                                <defs>
                                                    <linearGradient id="colorAttention" x1="0" y1="0" x2="0" y2="1">
                                                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.8} />
                                                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                                                    </linearGradient>
                                                </defs>
                                                <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" vertical={false} />
                                                <XAxis dataKey="name" stroke="#718096" tick={{ fill: '#a0aec0' }} axisLine={false} tickLine={false} />
                                                <YAxis stroke="#718096" tick={{ fill: '#a0aec0' }} axisLine={false} tickLine={false} />
                                                <Tooltip content={<CustomTooltip />} />
                                                <Area
                                                    type="monotone"
                                                    dataKey="attention"
                                                    stroke="#60a5fa"
                                                    strokeWidth={3}
                                                    fillOpacity={1}
                                                    fill="url(#colorAttention)"
                                                    animationDuration={1500}
                                                />
                                            </AreaChart>
                                        </ResponsiveContainer>
                                    </div>
                                    <div className="mt-4 flex justify-between items-center px-2">
                                        <div className="flex items-center gap-2">
                                            <div className="w-3 h-3 rounded-full bg-blue-500"></div>
                                            <span className="text-xs text-gray-400">Peak Focus Zone</span>
                                        </div>
                                        <div className="text-xs text-gray-500 hidden md:block">
                                            NeuroBright AI tracks this based on engagement speed and accuracy.
                                        </div>
                                    </div>
                                </div>
                            ) : (
                                <EmptyState
                                    message="Your learning activity waveform will appear here once you begin studying modules. It tracks your focus and attention over time."
                                    buttonText="Start Learning"
                                />
                            )}
                        </DashboardCard>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                            <DashboardCard title="Skills Matrix">
                                <EmptyState
                                    message="No skills mapped. Complete topics to see your skill tree grow."
                                    buttonText="View Roadmap"
                                />
                            </DashboardCard>

                            <DashboardCard title="Certifications">
                                <EmptyState
                                    message="Earn a certificate by defeating the final boss at the end of a master roadmap."
                                    buttonText="View Awards"
                                />
                            </DashboardCard>
                        </div>
                    </main>
                </div>
            </div>
        </div>
    );
};

export default PersonalDashboard;